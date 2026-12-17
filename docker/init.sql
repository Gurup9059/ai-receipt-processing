
CREATE DATABASE IF NOT EXISTS receipt_processing
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE receipt_processing;

CREATE TABLE IF NOT EXISTS receipts (
    id INT NOT NULL AUTO_INCREMENT,
    merchant_name VARCHAR(255) DEFAULT NULL,
    merchant_address TEXT DEFAULT NULL,
    receipt_date VARCHAR(20) DEFAULT NULL,
    receipt_time VARCHAR(20) DEFAULT NULL,
    total_amount DECIMAL(12,2) DEFAULT NULL,
    tax_amount DECIMAL(12,2) DEFAULT NULL,
    currency VARCHAR(10) DEFAULT NULL,
    image_file VARCHAR(255) NOT NULL,
    status VARCHAR(30) DEFAULT NULL,
    error TEXT DEFAULT NULL,
    created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    quality_status VARCHAR(30) DEFAULT NULL,
    review_reason TEXT DEFAULT NULL,
    info_reason TEXT DEFAULT NULL,
    validation_status VARCHAR(30) DEFAULT NULL,
    invalid_reason TEXT DEFAULT NULL,
    validation_review_reason TEXT DEFAULT NULL,
    prompt_token_count INT DEFAULT 0,
    candidates_token_count INT DEFAULT 0,
    total_token_count INT DEFAULT 0,
    processing_time_seconds DECIMAL(10,3) DEFAULT 0.000,
    confidence_status VARCHAR(10) DEFAULT NULL,
    confidence_reason TEXT DEFAULT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY image_file (image_file)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci;
