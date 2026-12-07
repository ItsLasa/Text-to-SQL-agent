-- Run as MySQL root/admin
CREATE USER IF NOT EXISTS 'ai_analyst'@'%' IDENTIFIED BY 'replace_with_strong_password';
GRANT SELECT ON analytics_db.* TO 'ai_analyst'@'%';
REVOKE INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, FILE ON *.* FROM 'ai_analyst'@'%';
FLUSH PRIVILEGES;

-- Verify permissions
SHOW GRANTS FOR 'ai_analyst'@'%';
