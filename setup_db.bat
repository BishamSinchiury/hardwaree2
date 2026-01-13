@echo off
echo Setting up Hardware Store Database...

:: Try creating database as 'postgres' user with the provided password
set PGPASSWORD=Bisham@0411
echo Dropping/Creating Database hardware_store_db as postgres user...
psql -U postgres -h localhost -c "DROP DATABASE IF EXISTS hardware_store_db;" postgres
psql -U postgres -h localhost -c "CREATE DATABASE hardware_store_db;" postgres

:: Grant privileges to canteen_user
psql -U postgres -h localhost -c "GRANT ALL PRIVILEGES ON DATABASE hardware_store_db TO canteen_user;" postgres
psql -U postgres -h localhost -d hardware_store_db -c "GRANT ALL ON SCHEMA public TO canteen_user;"

:: Apply Schema as canteen_user (or postgres if canteen_user has issues with schemas)
set PGPASSWORD=canteen@1011
echo Applying Schema...
psql -U canteen_user -h localhost -d hardware_store_db -f hardware_store_schema.sql

echo Database Setup Complete!
pause
