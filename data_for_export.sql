-- хранимая процедура DataForExport для базы данных MySQL, полный код из HeidiSQL

CREATE DEFINER=`admin`@`%` PROCEDURE `DataForExport`(
	IN `device_id` INT,
	IN `start_date` DATE,
	IN `end_date` DATE
)
LANGUAGE SQL
NOT DETERMINISTIC
CONTAINS SQL
SQL SECURITY DEFINER
COMMENT ''
BEGIN

SELECT dt, temperature, ln_level FROM cryo
WHERE device_number=device_id AND
DATE(dt) BETWEEN start_date AND end_date;

END
