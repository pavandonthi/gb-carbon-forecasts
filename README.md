# GB carbon forecasts

Would a fleet operator pick a cleaner two-hour charging window using the
forecast available at 6 pm the night before? To test that later, I need
to keep the forecasts as they change.

Run `python collect.py` with Python 3.11 or newer. It saves the next
48 hours of [NESO national forecasts](https://api.carbonintensity.org.uk/)
in `captures/`. Carbon intensity is in gCO₂/kWh. The receipt time records
when the download finished. The source may have published it earlier.

To save two consecutive observations, run
`python collect.py --output-dir captures/day02 --count 2`. Each request
has a 30-second socket timeout and prints its saved path. Keep custom
directories under `captures/` or outside the repository.

Run `python -m unittest` for the offline tests.

The GitHub workflow requests a snapshot every two hours at minute 17 UTC.
Runs can be late or missed. Download the artifacts before their 60-day
retention period ends. The collector does not reconstruct missed forecasts.
