-- ============================================================
-- 校园设施报修系统 数据库初始化脚本（MySQL 8.0）
-- 由 SQLAlchemy 模型自动导出，与后端 create_all 保持一致
-- 用法：mysql -u root -p < init.sql
-- 注意：脚本会先 DROP 同名表，请勿对已有生产库执行
-- 注意：脚本会先 DROP 同名表，请勿对已有生产库执行
-- ============================================================

CREATE DATABASE IF NOT EXISTS `campus_repair` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `campus_repair`;
SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS `repair_record`;
DROP TABLE IF EXISTS `repair_order_log`;
DROP TABLE IF EXISTS `repair_evaluation`;
DROP TABLE IF EXISTS `file_attachment`;
DROP TABLE IF EXISTS `complaint`;
DROP TABLE IF EXISTS `support_message`;
DROP TABLE IF EXISTS `repair_order`;
DROP TABLE IF EXISTS `operation_authorization`;
DROP TABLE IF EXISTS `operation_audit_log`;
DROP TABLE IF EXISTS `support_session`;
DROP TABLE IF EXISTS `repair_staff`;
DROP TABLE IF EXISTS `refresh_token`;
DROP TABLE IF EXISTS `operation_request`;
DROP TABLE IF EXISTS `notification`;
DROP TABLE IF EXISTS `agent_session`;
DROP TABLE IF EXISTS `user`;
DROP TABLE IF EXISTS `repair_knowledge`;
DROP TABLE IF EXISTS `facility`;
DROP TABLE IF EXISTS `campus_building`;
DROP TABLE IF EXISTS `agent_message`;

CREATE TABLE agent_message (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	session_id VARCHAR(32) NOT NULL, 
	`role` VARCHAR(16) NOT NULL, 
	content TEXT NOT NULL, 
	payload JSON, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE campus_building (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(64) NOT NULL, 
	campus_area VARCHAR(64), 
	floors INTEGER NOT NULL, 
	description VARCHAR(255), 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);

CREATE TABLE facility (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	facility_name VARCHAR(100) NOT NULL, 
	category VARCHAR(50) NOT NULL, 
	building VARCHAR(64) NOT NULL, 
	floor VARCHAR(16) NOT NULL, 
	location VARCHAR(255) NOT NULL, 
	status VARCHAR(16) NOT NULL, 
	remark VARCHAR(255), 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE repair_knowledge (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	title VARCHAR(120) NOT NULL, 
	category VARCHAR(50) NOT NULL, 
	keywords VARCHAR(255) NOT NULL, 
	content TEXT NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE user (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	username VARCHAR(32) NOT NULL, 
	password_hash VARCHAR(72) NOT NULL, 
	real_name VARCHAR(32) NOT NULL, 
	phone VARCHAR(20), 
	email VARCHAR(64), 
	`role` VARCHAR(16) NOT NULL, 
	status VARCHAR(16) NOT NULL, 
	avatar VARCHAR(255), 
	last_login_at DATETIME, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (username)
);

CREATE TABLE agent_session (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	session_id VARCHAR(32) NOT NULL, 
	user_id INTEGER NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	status INTEGER NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (session_id), 
	FOREIGN KEY(user_id) REFERENCES user (id) ON DELETE CASCADE
);

CREATE TABLE notification (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER NOT NULL, 
	type VARCHAR(24) NOT NULL, 
	title VARCHAR(100) NOT NULL, 
	content VARCHAR(500) NOT NULL, 
	order_id BIGINT, 
	is_read BOOL NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES user (id) ON DELETE CASCADE
);

CREATE TABLE operation_request (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	request_no VARCHAR(32) NOT NULL, 
	customer_id INTEGER NOT NULL, 
	operator_id INTEGER NOT NULL, 
	operation_type VARCHAR(32) NOT NULL, 
	target_id INTEGER, 
	operation_params JSON NOT NULL, 
	reason VARCHAR(500) NOT NULL, 
	status VARCHAR(24) NOT NULL, 
	execution_result VARCHAR(500), 
	authorized_at DATETIME, 
	executed_at DATETIME, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (request_no), 
	FOREIGN KEY(customer_id) REFERENCES user (id), 
	FOREIGN KEY(operator_id) REFERENCES user (id)
);

CREATE TABLE refresh_token (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER NOT NULL, 
	token_hash VARCHAR(64) NOT NULL, 
	expires_at DATETIME NOT NULL, 
	revoked_at DATETIME, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES user (id) ON DELETE CASCADE, 
	UNIQUE (token_hash)
);

CREATE TABLE repair_staff (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	user_id INTEGER NOT NULL, 
	skill_type VARCHAR(100) NOT NULL, 
	work_status VARCHAR(16) NOT NULL, 
	rating FLOAT NOT NULL, 
	completed_count INTEGER NOT NULL, 
	service_area VARCHAR(100), 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES user (id) ON DELETE CASCADE
);

CREATE TABLE support_session (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	customer_id INTEGER NOT NULL, 
	support_id INTEGER, 
	status VARCHAR(16) NOT NULL, 
	subject VARCHAR(120) NOT NULL, 
	last_message VARCHAR(255) NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(customer_id) REFERENCES user (id), 
	FOREIGN KEY(support_id) REFERENCES user (id)
);

CREATE TABLE operation_audit_log (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	request_id INTEGER NOT NULL, 
	operator_id INTEGER NOT NULL, 
	customer_id INTEGER NOT NULL, 
	operation_type VARCHAR(32) NOT NULL, 
	operation_result VARCHAR(32) NOT NULL, 
	before_data JSON, 
	after_data JSON, 
	detail TEXT, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(request_id) REFERENCES operation_request (id) ON DELETE CASCADE, 
	FOREIGN KEY(operator_id) REFERENCES user (id), 
	FOREIGN KEY(customer_id) REFERENCES user (id)
);

CREATE TABLE operation_authorization (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	request_id INTEGER NOT NULL, 
	customer_id INTEGER NOT NULL, 
	authorized BOOL NOT NULL, 
	scope JSON NOT NULL, 
	authorized_at DATETIME NOT NULL, 
	expires_at DATETIME NOT NULL, 
	revoked_at DATETIME, 
	PRIMARY KEY (id), 
	UNIQUE (request_id), 
	FOREIGN KEY(request_id) REFERENCES operation_request (id) ON DELETE CASCADE, 
	FOREIGN KEY(customer_id) REFERENCES user (id)
);

CREATE TABLE repair_order (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	order_no VARCHAR(32) NOT NULL, 
	user_id INTEGER NOT NULL, 
	facility_id INTEGER, 
	building VARCHAR(64) NOT NULL, 
	floor VARCHAR(16) NOT NULL, 
	room VARCHAR(64) NOT NULL, 
	fault_category VARCHAR(50) NOT NULL, 
	fault_description TEXT NOT NULL, 
	urgency VARCHAR(16) NOT NULL, 
	images JSON NOT NULL, 
	repair_staff_id INTEGER, 
	status VARCHAR(24) NOT NULL, 
	source VARCHAR(16) NOT NULL, 
	appointment_time DATETIME, 
	submit_time DATETIME NOT NULL, 
	dispatch_time DATETIME, 
	accept_time DATETIME, 
	finish_time DATETIME, 
	rating INTEGER, 
	reject_reason VARCHAR(255), 
	cancel_reason VARCHAR(255), 
	reopen_count INTEGER NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (order_no), 
	FOREIGN KEY(user_id) REFERENCES user (id), 
	FOREIGN KEY(facility_id) REFERENCES facility (id), 
	FOREIGN KEY(repair_staff_id) REFERENCES repair_staff (id)
);

CREATE TABLE support_message (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	session_id INTEGER NOT NULL, 
	sender_id INTEGER NOT NULL, 
	sender_role VARCHAR(16) NOT NULL, 
	content TEXT NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(session_id) REFERENCES support_session (id) ON DELETE CASCADE, 
	FOREIGN KEY(sender_id) REFERENCES user (id)
);

CREATE TABLE complaint (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	order_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	reason TEXT NOT NULL, 
	status VARCHAR(16) NOT NULL, 
	handle_result VARCHAR(500), 
	handled_by INTEGER, 
	handled_at DATETIME, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(order_id) REFERENCES repair_order (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES user (id), 
	FOREIGN KEY(handled_by) REFERENCES user (id)
);

CREATE TABLE file_attachment (
	id VARCHAR(32) NOT NULL, 
	owner_id INTEGER NOT NULL, 
	order_id INTEGER, 
	filename VARCHAR(128) NOT NULL, 
	path VARCHAR(255) NOT NULL, 
	mime VARCHAR(64) NOT NULL, 
	size INTEGER NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(owner_id) REFERENCES user (id), 
	FOREIGN KEY(order_id) REFERENCES repair_order (id) ON DELETE SET NULL
);

CREATE TABLE repair_evaluation (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	order_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	staff_id INTEGER, 
	rating INTEGER NOT NULL, 
	tags JSON NOT NULL, 
	content VARCHAR(500), 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (order_id), 
	FOREIGN KEY(order_id) REFERENCES repair_order (id) ON DELETE CASCADE, 
	FOREIGN KEY(user_id) REFERENCES user (id), 
	FOREIGN KEY(staff_id) REFERENCES repair_staff (id)
);

CREATE TABLE repair_order_log (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	order_id INTEGER NOT NULL, 
	operator_id INTEGER, 
	operator_name VARCHAR(32) NOT NULL, 
	action VARCHAR(32) NOT NULL, 
	from_status VARCHAR(24), 
	to_status VARCHAR(24), 
	remark VARCHAR(500), 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(order_id) REFERENCES repair_order (id) ON DELETE CASCADE, 
	FOREIGN KEY(operator_id) REFERENCES user (id)
);

CREATE TABLE repair_record (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	order_id INTEGER NOT NULL, 
	staff_id INTEGER, 
	record_type VARCHAR(16) NOT NULL, 
	content TEXT NOT NULL, 
	images JSON NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(order_id) REFERENCES repair_order (id) ON DELETE CASCADE, 
	FOREIGN KEY(staff_id) REFERENCES repair_staff (id)
);

SET FOREIGN_KEY_CHECKS = 1;

-- 表结构创建完成后，运行 python -m scripts.init_db 写入演示数据。