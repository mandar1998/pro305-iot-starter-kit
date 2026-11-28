-- PRO305 starter: local greenhouse database (MySQL / MariaDB)
CREATE DATABASE IF NOT EXISTS greenhouse;
USE greenhouse;

CREATE TABLE IF NOT EXISTS node (
  node_id     VARCHAR(20) PRIMARY KEY,
  location    VARCHAR(50) NOT NULL DEFAULT 'greenhouse'
);

CREATE TABLE IF NOT EXISTS reading (
  reading_id  BIGINT AUTO_INCREMENT PRIMARY KEY,
  node_id     VARCHAR(20) NOT NULL,
  recorded_at DATETIME NOT NULL,
  temp_c      DECIMAL(5,2),
  humidity    DECIMAL(5,2),
  light_pct   TINYINT UNSIGNED,
  soil_pct    TINYINT UNSIGNED,
  motion      BOOLEAN,
  simulated   BOOLEAN NOT NULL DEFAULT FALSE,   -- TRUE for script-generated history
  FOREIGN KEY (node_id) REFERENCES node(node_id),
  INDEX (node_id, recorded_at)
);

CREATE TABLE IF NOT EXISTS actuator_event (
  event_id    BIGINT AUTO_INCREMENT PRIMARY KEY,
  node_id     VARCHAR(20) NOT NULL,
  recorded_at DATETIME NOT NULL,
  actuator    VARCHAR(20) NOT NULL,
  state       ENUM('ON','OFF') NOT NULL,
  reason      VARCHAR(50),
  simulated   BOOLEAN NOT NULL DEFAULT FALSE,
  FOREIGN KEY (node_id) REFERENCES node(node_id)
);

-- least-privilege user for the gateway (change the password)
CREATE USER IF NOT EXISTS 'gateway'@'localhost' IDENTIFIED BY 'ChangeMe123!';
GRANT SELECT, INSERT ON greenhouse.* TO 'gateway'@'localhost';
FLUSH PRIVILEGES;
