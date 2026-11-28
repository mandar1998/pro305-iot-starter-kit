-- PRO305 A3 additions (run after the A2 schema.sql)
USE greenhouse;

CREATE TABLE IF NOT EXISTS node_status (
  node_id    VARCHAR(20) PRIMARY KEY,
  status     ENUM('online','offline') NOT NULL,
  updated_at DATETIME NOT NULL,
  FOREIGN KEY (node_id) REFERENCES node(node_id)
);

CREATE TABLE IF NOT EXISTS alert (
  alert_id    BIGINT AUTO_INCREMENT PRIMARY KEY,
  node_id     VARCHAR(20) NOT NULL,
  raised_at   DATETIME NOT NULL,
  alert_type  VARCHAR(30) NOT NULL,
  message     VARCHAR(200) NOT NULL,
  FOREIGN KEY (node_id) REFERENCES node(node_id)
);

-- the gateway also needs UPDATE (for node_status)
GRANT SELECT, INSERT, UPDATE ON greenhouse.* TO 'gateway'@'localhost';
FLUSH PRIVILEGES;
