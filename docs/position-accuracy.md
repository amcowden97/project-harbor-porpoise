# Vessel position accuracy audit

The development fixture and replay positions were reviewed against NOAA
nautical-chart context and OpenStreetMap shoreline geometry. The original
points resolved to buildings, roads, parking areas, or other land features.
They have been replaced with representative development positions in
navigable water.

## Fixture corrections

| Vessel | Previous position | Corrected position | Waterway |
| --- | --- | --- | --- |
| WASHINGTON FERRY | 47.5812, -122.6248 | 47.5610, -122.6180 | Sinclair Inlet, east of Bremerton terminal |
| PUGET SOUND TRADER | 47.5560, -122.6720 | 47.5500, -122.6580 | Sinclair Inlet |
| SINCLAIR TUG | 47.5495, -122.6360 | 47.5520, -122.6380 | Sinclair Inlet |
| KITSAP CATCH | 47.6010, -122.7010 | 47.62334, -122.68831 | Dyes Inlet |
| SALISH BREEZE | 47.5730, -122.6530 | 47.58426, -122.64736 | Port Washington Narrows |

The Dyes Inlet point is based on Washington Department of Ecology marine
monitoring station
[DYE004](https://apps.ecology.wa.gov/eim/search/SMP/MarineAmbientSingleStationOverview.aspx?FocusTab=true&LocationUserIDAliasSearchFlag=True&LocationUserIdSearchType=Equals&LocationUserIds=DYE004&ResultType=MarineAmbientOverview&StudyMonitoringProgramUserId=MarineAmbient&StudyMonitoringProgramUserIdSearchType=Equals).
The Port Washington Narrows point uses the named channel location published in
[USGS-derived geographic data](https://www.topozone.com/washington/kitsap-wa/channel/port-washington-narrows/).
[NOAA station 9445958](https://tidesandcurrents.noaa.gov/stationhome.html?id=9445958)
and [NOAA ENC products](https://charts.noaa.gov/ENCs/ENCs.shtml) establish the
Bremerton/Sinclair Inlet reference context.

## Replay track review

The Washington Ferry replay now proceeds east-southeast from Bremerton through
continuous Sinclair Inlet water. Its course and heading values were updated to
match that movement. The Sinclair Tug replay stays on an east-west line within
the inlet. No corrected straight-line replay segment crosses mapped shoreline.
Route snapping is intentionally not implemented.

## Coordinate debug view

Append `?debug=coordinates` to the dashboard URL to add a six-pixel red point
at each exact reported coordinate. The point and vessel marker both use
MapLibre's `center` anchor. This development-only overlay is omitted unless the
query parameter is present.

The before and after screenshots use the dashboard's unchanged default zoom
level of 10:

- `docs/screenshots/position-accuracy-before-1366x768.png`
- `docs/screenshots/position-accuracy-after-1366x768.png`
