CREATE DATABASE IF NOT EXISTS vote_bank_db;
USE vote_bank_db;

-- Users (voters + admins) 
CREATE TABLE IF NOT EXISTS users (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)  UNIQUE NOT NULL,
    password_hash VARCHAR(64)  NOT NULL,
    voter_id      VARCHAR(20)  UNIQUE NOT NULL,
    full_name     VARCHAR(100) NOT NULL,
    age           INT          NOT NULL,
    constituency  VARCHAR(100) NOT NULL,
    role          ENUM('voter','admin') DEFAULT 'voter',
    is_active     TINYINT(1)   DEFAULT 1,
    created_at    DATETIME     DEFAULT CURRENT_TIMESTAMP
);

-- Elections 
CREATE TABLE IF NOT EXISTS elections (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    title       VARCHAR(200) NOT NULL,
    description TEXT,
    start_date  DATE,
    end_date    DATE,
    status      ENUM('active','closed') DEFAULT 'active',
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Candidates
CREATE TABLE IF NOT EXISTS candidates (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    party       VARCHAR(100),
    election_id INT NOT NULL,
    vote_count  INT DEFAULT 0,
    is_active   TINYINT(1) DEFAULT 1,
    FOREIGN KEY (election_id) REFERENCES elections(id) ON DELETE CASCADE
);

-- Votes(transaction-safe)
CREATE TABLE IF NOT EXISTS votes (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    voter_id     VARCHAR(20) NOT NULL,
    election_id  INT NOT NULL,
    candidate_id INT NOT NULL,
    voted_at     DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_vote (voter_id, election_id),   -- one vote per election
    FOREIGN KEY (election_id)  REFERENCES elections(id),
    FOREIGN KEY (candidate_id) REFERENCES candidates(id)
);

-- Default admin account
INSERT IGNORE INTO users (username, password_hash, voter_id, full_name, age, constituency, role, is_active)
VALUES (
    'admin',
    SHA2('admin123', 256),
    'ADMIN-001',
    'System Administrator',
    30,
    'N/A',
    'admin',
    1
);

-- Sample election & candidates
INSERT IGNORE INTO elections (id, title, description, start_date, end_date, status)
VALUES (1, 'General Election 2025', 'National parliamentary election', '2025-01-01', '2025-12-31', 'active');

INSERT IGNORE INTO candidates (id, name, party, election_id, vote_count, is_active) VALUES
(1, 'Arun Kumar',   'National Progressive Party', 1, 0, 1),
(2, 'Meena Sharma', 'United Democratic Front',    1, 0, 1),
(3, 'Ravi Nair',    'People\'s Alliance',          1, 0, 1);
