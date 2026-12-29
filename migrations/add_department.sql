-- Adds the department column to an EXISTING UniGreen database.
-- Run this once in MySQL Workbench if you don't want to re-run unigreen_mysql.sql.
USE unigreen;

ALTER TABLE users ADD COLUMN department VARCHAR(60) NULL AFTER role;

UPDATE users SET department = 'Computer Engineering' WHERE email = 'fizza.fatima@student.uet.edu.pk';
UPDATE users SET department = 'Computer Engineering' WHERE email = 'charisma.angel@student.uet.edu.pk';
UPDATE users SET department = 'Computer Engineering' WHERE email = 'irta.rehman@student.uet.edu.pk';
UPDATE users SET department = 'Electrical Engineering' WHERE email = 'ahmed.khan@student.uet.edu.pk';
UPDATE users SET department = 'Computer Science' WHERE email = 'ayesha.siddiqui@student.uet.edu.pk';
UPDATE users SET department = 'Mechanical Engineering' WHERE email = 'hamza.tariq@student.uet.edu.pk';
UPDATE users SET department = 'Civil Engineering' WHERE email = 'zainab.hussain@student.uet.edu.pk';
UPDATE users SET department = 'Electrical Engineering' WHERE email = 'usman.ali@student.uet.edu.pk';
UPDATE users SET department = 'Computer Science' WHERE email = 'maryam.iqbal@student.uet.edu.pk';
UPDATE users SET department = 'Mechanical Engineering' WHERE email = 'bilal.ahmed@student.uet.edu.pk';
UPDATE users SET department = 'Chemical Engineering' WHERE email = 'hira.javed@student.uet.edu.pk';
UPDATE users SET department = 'Civil Engineering' WHERE email = 'saad.qureshi@student.uet.edu.pk';
