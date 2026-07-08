CREATE DATABASE IF NOT EXISTS dc_monitor CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE dc_monitor;

CREATE TABLE IF NOT EXISTS host_detail (
    hostid VARCHAR(32) PRIMARY KEY,
    hostname VARCHAR(128) NOT NULL,
    owner VARCHAR(64) NOT NULL,
    model VARCHAR(64) NOT NULL,
    location1 VARCHAR(64) NOT NULL,
    location2 VARCHAR(64) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS mod_detail (
    `mod` VARCHAR(32) PRIMARY KEY,
    `type` VARCHAR(16) NOT NULL,
    `desc` VARCHAR(128) NOT NULL,
    unit VARCHAR(32) NOT NULL,
    tag VARCHAR(64) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS disk_tsar (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    ts BIGINT NOT NULL,
    hostid VARCHAR(32) NOT NULL,
    `type` VARCHAR(16) NOT NULL,
    `mod` VARCHAR(32) NOT NULL,
    value DOUBLE NOT NULL,
    tag VARCHAR(64) NOT NULL,
    dt DATETIME GENERATED ALWAYS AS (FROM_UNIXTIME(ts/1000)) STORED,
    INDEX idx_disk_host_ts (hostid, ts),
    INDEX idx_disk_ts (ts),
    INDEX idx_disk_mod (`mod`),
    INDEX idx_disk_tag (tag)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS pref_tsar (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    ts BIGINT NOT NULL,
    hostid VARCHAR(32) NOT NULL,
    `type` VARCHAR(16) NOT NULL,
    `mod` VARCHAR(32) NOT NULL,
    value DOUBLE NOT NULL,
    tag VARCHAR(64) NOT NULL,
    dt DATETIME GENERATED ALWAYS AS (FROM_UNIXTIME(ts/1000)) STORED,
    INDEX idx_pref_host_ts (hostid, ts),
    INDEX idx_pref_ts (ts),
    INDEX idx_pref_mod (`mod`),
    INDEX idx_pref_tag (tag)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
