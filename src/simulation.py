"""Araçlar kayıt, egzoz ve fren testlerinden sırayla geçer.

İlk başarısızlıkta araç ortak ayar istasyonuna gider ve aynı testin kuyruğuna döner.
Aynı testte ikinci kez başarısız olan araç reddedilir. Her testin deneme sayısı ayrı tutulur."""
from __future__ import annotations

import random
from typing import Callable, Iterable

import simpy

from .config import SimulationConfig
from .contracts import STAGES, RunResult, Snapshot, VehicleResult, Visit

# Doğrulama testlerinde True değeri, aracın ilgili denemede başarısız olduğunu gösterir.
FailureDecider = Callable[[int, str, int], bool]

TESTS = ("emissions", "brake")


class _Station:
    """İstasyonun kaynaklarını, rastgele sayı üretecini ve olay kayıtlarını tutar."""

    def __init__(self, config: SimulationConfig, seed: int,
                 failure_decider: FailureDecider | None):
        self.config = config
        self.rng = random.Random(seed)
        self.failure_decider = failure_decider
        self.env = simpy.Environment()
        self.capacities = {
            "registration": config.registration_clerks,
            "emissions": config.emissions_lanes,
            "brake": config.brake_lanes,
            "adjustment": config.mechanics,
        }
        for stage, capacity in self.capacities.items():
            if capacity < 1:
                raise ValueError(f"{stage} capacity must be at least 1")
        # Araçlar geliş sırasına göre işlem görür.
        self.resources = {stage: simpy.Resource(self.env, capacity=capacity)
                          for stage, capacity in self.capacities.items()}
        self.queues = dict.fromkeys(STAGES, 0)
        self.busy = dict.fromkeys(STAGES, 0)
        self.in_system = 0
        self.arrivals = 0
        self.visits: list[Visit] = []
        self.vehicles: list[VehicleResult] = []
        self.history: list[Snapshot] = []
        self._record()

    def _record(self) -> None:
        """Her değişiklikten sonra durumun bir kopyasını kaydeder."""
        self.history.append(Snapshot(self.env.now, dict(self.queues),
                                     dict(self.busy), self.in_system))

    def service_time(self, stage: str) -> float:
        c, rng = self.config, self.rng
        if stage == "registration":
            # Parametre sırası en küçük değer, en büyük değer ve moddur.
            return rng.triangular(c.registration_min, c.registration_max,
                                  c.registration_mode)
        if stage == "emissions":
            # Süre sıfır veya negatif çıkarsa yeniden örnek alınır.
            while True:
                duration = rng.normalvariate(c.emissions_mean, c.emissions_std)
                if duration > 0:
                    return duration
        if stage == "brake":
            return rng.uniform(c.brake_min, c.brake_max)
        if stage == "adjustment":
            return rng.expovariate(1.0 / c.adjustment_mean)
        raise ValueError(stage)

    def test_fails(self, vehicle_id: int, stage: str, attempt: int) -> bool:
        if self.failure_decider is not None:
            return bool(self.failure_decider(vehicle_id, stage, attempt))
        c = self.config
        first = c.emissions_failure if stage == "emissions" else c.brake_failure
        probability = first if attempt == 1 else c.retest_failure
        return self.rng.random() < probability

    def serve(self, vehicle_id: int, stage: str):
        """Araç sıraya girer ve işlem bitince kaynağı serbest bırakır."""
        queued_at = self.env.now
        self.queues[stage] += 1
        self._record()
        with self.resources[stage].request() as request:
            yield request
            started_at = self.env.now
            self.queues[stage] -= 1
            self.busy[stage] += 1
            self._record()
            yield self.env.timeout(self.service_time(stage))
            self.busy[stage] -= 1
            self._record()
        self.visits.append(Visit(vehicle_id, stage, queued_at, started_at, self.env.now))

    def vehicle(self, vehicle_id: int):
        arrived_at = self.env.now
        self.in_system += 1
        self._record()

        yield from self.serve(vehicle_id, "registration")

        outcome = "direct_pass"
        for stage in TESTS:
            attempt = 1
            while True:
                yield from self.serve(vehicle_id, stage)
                if not self.test_fails(vehicle_id, stage, attempt):
                    break
                if attempt == 2:
                    outcome = "rejected"
                    break
                yield from self.serve(vehicle_id, "adjustment")
                attempt = 2
                outcome = "retest_pass"
            if outcome == "rejected":
                break

        self.in_system -= 1
        self._record()
        self.vehicles.append(VehicleResult(vehicle_id, arrived_at, self.env.now, outcome))

    def arrivals_process(self, arrival_times: Iterable[float] | None):
        """İlk araç bir geliş aralığı sonra gelir. Kapanış anında ve sonrasında araç kabul edilmez."""
        cutoff = self.config.arrival_cutoff
        if arrival_times is None:
            def times():
                t = 0.0
                while True:
                    t += self.rng.expovariate(1.0 / self.config.arrival_mean)
                    yield t
            source = times()
        else:
            source = iter(sorted(arrival_times))
        for t in source:
            if t >= cutoff:
                break
            yield self.env.timeout(t - self.env.now)
            self.arrivals += 1
            self.env.process(self.vehicle(self.arrivals))


def trace_tables(result: RunResult) -> dict[str, list[dict]]:
    """Kayıtları tablo satırlarına dönüştürür. Her istasyonun kuyruk uzunluğu ve meşgul kaynak sayısı ayrı sütunlarda yer alır."""
    visits = [{"vehicle_id": v.vehicle_id, "stage": v.stage, "queued_at": v.queued_at,
               "started_at": v.started_at, "ended_at": v.ended_at,
               "wait": v.started_at - v.queued_at, "service": v.ended_at - v.started_at}
              for v in result.visits]
    vehicles = [{"vehicle_id": v.vehicle_id, "arrived_at": v.arrived_at,
                 "departed_at": v.departed_at, "system_time": v.departed_at - v.arrived_at,
                 "outcome": v.outcome}
                for v in result.vehicles]
    history = [{"time": s.time, "in_system": s.in_system,
                **{f"queue_{stage}": s.queues[stage] for stage in STAGES},
                **{f"busy_{stage}": s.busy[stage] for stage in STAGES}}
               for s in result.history]
    return {"visits": visits, "vehicles": vehicles, "history": history}


def export_trace_csv(result: RunResult, folder) -> list:
    """Ziyaret, araç ve durum tablolarını CSV dosyalarına kaydeder ve dosya yollarını döndürür."""
    import csv
    from pathlib import Path

    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, rows in trace_tables(result).items():
        path = folder / f"{name}.csv"
        with path.open("w", newline="", encoding="utf-8") as handle:
            if rows:
                writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        paths.append(path)
    return paths


def run_simulation(config: SimulationConfig, seed: int, *,
                   failure_decider: FailureDecider | None = None,
                   arrival_times: Iterable[float] | None = None) -> RunResult:
    """Bir iş gününü simüle eder. Araç kabulü sona erdikten sonra içerideki tüm araçların işlemleri tamamlanır."""
    station = _Station(config, seed, failure_decider)
    station.env.process(station.arrivals_process(arrival_times))
    station.env.run()
    observation_end = max(config.arrival_cutoff, station.env.now)
    if observation_end > station.env.now:
        station.env.run(until=observation_end)  # Sistem erken boşalırsa kapanışa kadar geçen boş süre de hesaba katılır.
    station._record()
    return RunResult(
        arrivals=station.arrivals,
        observation_end=observation_end,
        capacities=dict(station.capacities),
        visits=station.visits,
        vehicles=sorted(station.vehicles, key=lambda v: v.vehicle_id),
        history=station.history,
    )
