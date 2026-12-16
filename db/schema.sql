CREATE TABLE IF NOT EXISTS distributors (
    id          VARCHAR(64) PRIMARY KEY,
    name        VARCHAR(200) NOT NULL,
    region_code VARCHAR(64) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_bin;

CREATE TABLE IF NOT EXISTS sales_reps (
    id             VARCHAR(64) PRIMARY KEY,
    name           VARCHAR(200) NOT NULL,
    phone          VARCHAR(64) NOT NULL UNIQUE,
    distributor_id VARCHAR(64) NOT NULL,
    FOREIGN KEY (distributor_id) REFERENCES distributors(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_bin;

CREATE TABLE IF NOT EXISTS beats (
    id           VARCHAR(64) PRIMARY KEY,
    name         VARCHAR(200) NOT NULL,
    sales_rep_id VARCHAR(64) NOT NULL,
    day_of_week  VARCHAR(64) NOT NULL CHECK (day_of_week IN
        ('MONDAY','TUESDAY','WEDNESDAY','THURSDAY','FRIDAY','SATURDAY','SUNDAY')),
    UNIQUE (sales_rep_id, day_of_week),
    FOREIGN KEY (sales_rep_id) REFERENCES sales_reps(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_bin;

CREATE TABLE IF NOT EXISTS outlets (
    id           VARCHAR(64) PRIMARY KEY,
    name         VARCHAR(200) NOT NULL,
    beat_id      VARCHAR(64) NOT NULL,
    lat          DOUBLE NOT NULL CHECK (lat BETWEEN -90 AND 90),
    lng          DOUBLE NOT NULL CHECK (lng BETWEEN -180 AND 180),
    credit_limit NUMERIC(12,2) NOT NULL CHECK (credit_limit >= 0),
    current_due  NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (current_due >= 0),
    INDEX idx_outlets_beat (beat_id),
    FOREIGN KEY (beat_id) REFERENCES beats(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_bin;

CREATE TABLE IF NOT EXISTS products (
    id             VARCHAR(64) PRIMARY KEY,
    distributor_id VARCHAR(64) NOT NULL,
    sku_code       VARCHAR(64) NOT NULL,
    name           VARCHAR(200) NOT NULL,
    unit_price     NUMERIC(12,2) NOT NULL CHECK (unit_price > 0),
    stock_qty      INTEGER NOT NULL CHECK (stock_qty >= 0),
    UNIQUE KEY uq_products_sku (sku_code),
    FOREIGN KEY (distributor_id) REFERENCES distributors(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_bin;

CREATE TABLE IF NOT EXISTS visits (
    id              VARCHAR(64) PRIMARY KEY,
    sales_rep_id    VARCHAR(64) NOT NULL,
    outlet_id       VARCHAR(64) NOT NULL,
    lat             DOUBLE NOT NULL CHECK (lat BETWEEN -90 AND 90),
    lng             DOUBLE NOT NULL CHECK (lng BETWEEN -180 AND 180),
    distance_meters DOUBLE NOT NULL CHECK (distance_meters >= 0),
    checked_in_at   DATETIME(6) NOT NULL,
    INDEX idx_visits_rep_outlet_time (sales_rep_id, outlet_id, checked_in_at),
    FOREIGN KEY (sales_rep_id) REFERENCES sales_reps(id),
    FOREIGN KEY (outlet_id) REFERENCES outlets(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_bin;

CREATE TABLE IF NOT EXISTS orders (
    id           VARCHAR(64) PRIMARY KEY,
    outlet_id    VARCHAR(64) NOT NULL,
    sales_rep_id VARCHAR(64) NOT NULL,
    status       VARCHAR(64) NOT NULL CHECK (status IN ('CONFIRMED','REJECTED')),
    total_amount NUMERIC(12,2) NOT NULL CHECK (total_amount >= 0),
    created_at   DATETIME(6) NOT NULL,
    FOREIGN KEY (outlet_id) REFERENCES outlets(id),
    FOREIGN KEY (sales_rep_id) REFERENCES sales_reps(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_bin;

CREATE TABLE IF NOT EXISTS order_items (
    id         BIGINT AUTO_INCREMENT PRIMARY KEY,
    order_id   VARCHAR(64) NOT NULL,
    sku_code   VARCHAR(64) NOT NULL,
    qty        INTEGER NOT NULL CHECK (qty > 0),
    unit_price NUMERIC(12,2) NOT NULL CHECK (unit_price > 0),
    UNIQUE (order_id, sku_code),
    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    FOREIGN KEY (sku_code) REFERENCES products(sku_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_bin;
