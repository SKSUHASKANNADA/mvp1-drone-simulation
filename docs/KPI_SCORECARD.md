# MVP1 KPI Scorecard

Use this file during simulation runs and hardware progression.

## Reaction Timing Targets
- LiDAR detect latency: < 20 ms
- Decision latency: < 40 ms
- Command publish latency: < 20 ms
- PX4 response: < 50 ms
- Total reaction: < 130 ms
- Average reaction: < 100 ms
- Worst case: < 150 ms

## Simulation Gates
- Phase 2: 10 successful hover cycles
- Phase 5: 25 obstacle tests, zero collisions
- Phase 6: 80%+ room coverage, stuck time < 10 sec
- Final simulation gate: 50 collision-free missions

## Real Flight Gates
- 10 successful low-risk flights
- Failsafe and RC override validated
- Telemetry stable
- Battery health validated

## Log Template
| Date | Build Hash | Scenario | Runs | Collision Count | Avg Reaction (ms) | Worst (ms) | Result |
|------|------------|----------|------|-----------------|-------------------|------------|--------|
|      |            |          |      |                 |                   |            |        |
