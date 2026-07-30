# AIS source adapters

Harbor Porpoise ingests canonical vessel observations through `VesselSource`. Fixture and
replay providers use this boundary today; a future internet feed or local receiver implements
the same asynchronous `stream()` contract without changing the API or dashboard.

## Adapter responsibilities

An adapter owns transport setup, source-specific parsing, unit conversion, and normalization.
It must supply genuine navigation fields and timezone-aware observation timestamps, identify
itself with a stable source name, and surface configuration or transport failures as ingestion
errors. Optional source fields stay inside the adapter rather than leaking into the public
vessel response.

Internet adapters should keep credentials in deployment configuration, never source files or
health responses. They should respect provider rate limits and backoff guidance, reconnect with
bounded exponential backoff plus jitter, and distinguish temporary transport failures from
invalid records. Before selecting a provider, the project must review its licensing, retention,
attribution, and redistribution terms; access to a feed does not imply permission to republish
it.

## Local receivers

A later `LocalAisTcpSource` can consume decoded messages from `rtl_ais`, `aisdecoder`, `gpsd`,
Signal K, or a TCP/UDP NMEA stream. SDR tuning, antennas, serial devices, and service deployment
belong outside the adapter. The adapter begins at the decoded-message boundary, reconnects to
the local service, combines partial AIS messages as required, and emits canonical observations.

Fixture and replay modes remain first-class. They work offline, reproduce failures, support
deterministic automated tests, and let contributors develop without AIS coverage, hardware,
credentials, cost, or third-party availability.
