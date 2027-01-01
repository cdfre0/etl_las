-- One-time Snowflake setup. A person runs this in Snowsight with the role ACCOUNTADMIN; the pipeline never does.
-- Replace the two <placeholders> before running.

-- Stops the warehouse after 20 credits per month.
create resource monitor if not exists lfb_monitor with credit_quota = 20
    frequency = monthly start_timestamp = immediately
    triggers on 80 percent do notify on 100 percent do suspend;

create warehouse if not exists lfb_wh
    warehouse_size = xsmall auto_suspend = 60 auto_resume = true initially_suspended = true;
alter warehouse lfb_wh set resource_monitor = lfb_monitor;

create role if not exists lfb_role;
create database if not exists lfb_dev;
create schema if not exists lfb_dev.raw;

grant usage on warehouse lfb_wh to role lfb_role;
grant usage, create schema on database lfb_dev to role lfb_role;
grant all privileges on schema lfb_dev.raw to role lfb_role;

-- The user that the scripts log in with. It has a key instead of a password.
-- Paste the text between the header and footer lines of ~/.snowflake/lfb_key.pub.
create user if not exists lfb_service type = service
    default_role = lfb_role default_warehouse = lfb_wh;
alter user lfb_service set rsa_public_key = '<public key>';
grant role lfb_role to user lfb_service;

-- Your own login, so that you can open the tables and the dashboard in Snowsight.
grant role lfb_role to user <your_user>;
