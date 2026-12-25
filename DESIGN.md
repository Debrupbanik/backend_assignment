# Design Notes

## Concurrency
I subtract the credit in a single SQL update with a `credit_balance >= 1` filter instead of reading and saving in Python. The database locks the row during the update, so only 1 of the 5 requests succeeds and the other 4 fail with `402`.

## Idempotency Race
`(tenant, idempotency_key)` is unique in the database, so if two identical requests hit at the same time, the second one throws an `IntegrityError` and rolls back. I catch that error and return the existing job (`200` if the payload matches, `409` if not).

## Crash Recovery
In production I would use Celery + Redis instead of in-memory threads and store a `started_at` time on each job. A periodic task would check for jobs stuck in `PROCESSING` past a timeout and either retry them or mark them `FAILED` and refund 1 credit.
