"""Use cases. Each function is one thing the API can do: it ties the repositories (db/), the pipeline and
token metering together. Routes stay thin and only translate HTTP to these calls; they pass in the
request's database session."""
