CREATE TABLE IF NOT EXISTS bus_arrival (
bus_stop_code VARCHAR(10) NOT NULL,
service_no VARCHAR(10) NOT NULL,
operator VARCHAR(10),
bus_order SMALLINT NOT NULL,
origin_code VARCHAR(10),
destination_code VARCHAR(10),
estimated_arrival TIMESTAMPTZ NOT NULL,
monitored SMALLINT,
latitude DOUBLE PRECISION,
longitude DOUBLE PRECISION,
visit_number SMALLINT,
load VARCHAR(5),
feature VARCHAR(5),
bus_type VARCHAR(5),
fetched_at TIMESTAMPTZ NOT NULL,
PRIMARY KEY (bus_stop_code, service_no, bus_order, fetched_at)
)