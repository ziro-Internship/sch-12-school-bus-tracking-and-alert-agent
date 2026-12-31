# DATA_SCHEMA.md

## School Bus Tracking & Alert Agent --- Synthetic Data Schema

**Purpose:** Define the structured data used by the School Bus Tracking
& Alert Agent prototype. All sample records are fictional and are for
testing only.

## 1. Design overview

The prototype uses SQLite. The schema supports bus and route
information, assigned stops and students, GPS updates, parent
notifications, and approval of important announcements.

### Relationships

-   One route has many stops.
-   A bus is assigned to a route.
-   A student is assigned pickup and drop-off stops.
-   A bus has many GPS location records.
-   Notifications can be associated with a bus and student.
-   Approval records track review decisions for important announcements.

## 2. Tables and fields

### `routes`

  Field              Type      Rules / description
  ------------------ --------- ----------------------
  `route_id`         INTEGER   Primary key
  `route_name`       TEXT      Unique route name
  `start_location`   TEXT      Route starting point
  `end_location`     TEXT      Route ending point
  `is_active`        INTEGER   1 active, 0 inactive

### `buses`

  Field                   Type      Rules / description
  ----------------------- --------- ----------------------------------------
  `bus_id`                INTEGER   Primary key
  `registration_number`   TEXT      Unique fictional vehicle identifier
  `route_id`              INTEGER   Foreign key to `routes.route_id`
  `driver_name`           TEXT      Fictional driver display name
  `status`                TEXT      `active`, `inactive`, or `maintenance`

### `stops`

  Field              Type      Rules / description
  ------------------ --------- ----------------------------------
  `stop_id`          INTEGER   Primary key
  `route_id`         INTEGER   Foreign key to `routes.route_id`
  `stop_name`        TEXT      Stop display name
  `stop_order`       INTEGER   Sequence within route
  `latitude`         REAL      Synthetic latitude
  `longitude`        REAL      Synthetic longitude
  `scheduled_time`   TEXT      Planned local time, HH:MM

Constraint: `(route_id, stop_order)` should be unique.

### `students`

  Field                    Type      Rules / description
  ------------------------ --------- -------------------------------------
  `student_id`             INTEGER   Primary key
  `student_code`           TEXT      Unique fictional code
  `student_display_name`   TEXT      Fictional name or test label
  `pickup_stop_id`         INTEGER   Foreign key to `stops.stop_id`
  `dropoff_stop_id`        INTEGER   Foreign key to `stops.stop_id`
  `parent_contact_id`      TEXT      Fictional parent account identifier
  `is_active`              INTEGER   1 active, 0 inactive

### `gps_locations`

  Field           Type      Rules / description
  --------------- --------- ---------------------------------
  `location_id`   INTEGER   Primary key
  `bus_id`        INTEGER   Foreign key to `buses.bus_id`
  `latitude`      REAL      Reported latitude
  `longitude`     REAL      Reported longitude
  `speed_kmh`     REAL      Speed in km/h; zero or positive
  `recorded_at`   TEXT      ISO 8601 timestamp
  `source`        TEXT      `simulated` or `device`

### `notifications`

  ------------------------------------------------------------------------
  Field                    Type                    Rules / description
  ------------------------ ----------------------- -----------------------
  `notification_id`        INTEGER                 Primary key

  `bus_id`                 INTEGER                 Foreign key to
                                                   `buses.bus_id`

  `student_id`             INTEGER                 Optional foreign key to
                                                   `students.student_id`

  `recipient_contact_id`   TEXT                    Fictional recipient
                                                   account identifier

  `notification_type`      TEXT                    `approaching`,
                                                   `arrived`, `delay`, or
                                                   `incident`

  `message`                TEXT                    Notification text

  `status`                 TEXT                    `pending_approval`,
                                                   `approved`, `sent`, or
                                                   `rejected`

  `created_at`             TEXT                    ISO 8601 timestamp
  ------------------------------------------------------------------------

### `approvals`

  ---------------------------------------------------------------------------------
  Field                   Type                    Rules / description
  ----------------------- ----------------------- ---------------------------------
  `approval_id`           INTEGER                 Primary key

  `notification_id`       INTEGER                 Foreign key to
                                                  `notifications.notification_id`

  `reviewer_id`           TEXT                    Fictional transport-admin account
                                                  identifier

  `decision`              TEXT                    `pending`, `approved`, or
                                                  `rejected`

  `review_note`           TEXT                    Optional explanation

  `reviewed_at`           TEXT                    Nullable ISO 8601 timestamp
  ---------------------------------------------------------------------------------

## 3. Synthetic sample rows

All values below are fictional. Coordinates are illustrative and do not
identify real homes, schools, or routes.

### `routes`

    route_id route_name    start_location    end_location        is_active
  ---------- ------------- ----------------- ----------------- -----------
           1 North Route   School Campus A   North Test Stop             1
           2 East Route    School Campus A   East Test Stop              1

### `buses`

    bus_id registration_number     route_id driver_name     status
  -------- --------------------- ---------- --------------- --------
       101 TEST-BUS-101                   1 Driver Demo A   active
       102 TEST-BUS-102                   2 Driver Demo B   active

### `stops`

  --------------------------------------------------------------------------------------
     stop_id   route_id stop_name     stop_order   latitude   longitude scheduled_time
  ---------- ---------- ----------- ------------ ---------- ----------- ----------------
          11          1 North Test             1    17.4500     78.3800 08:00
                        Stop 1                                          

          12          1 North Test             2    17.4550     78.3850 08:10
                        Stop 2                                          

          21          2 East Test              1    17.4600     78.3900 08:05
                        Stop 1                                          
  --------------------------------------------------------------------------------------

### `students`

  ---------------------------------------------------------------------------------------------------------------------
    student_id student_code   student_display_name     pickup_stop_id   dropoff_stop_id parent_contact_id     is_active
  ------------ -------------- ---------------------- ---------------- ----------------- ------------------- -----------
           501 DEMO-STU-501   Student Demo A                       11                12 PARENT-DEMO-01                1

           502 DEMO-STU-502   Student Demo B                       21                21 PARENT-DEMO-02                1
  ---------------------------------------------------------------------------------------------------------------------

### `gps_locations`

  ---------------------------------------------------------------------------------------------------
    location_id     bus_id   latitude   longitude   speed_kmh recorded_at                 source
  ------------- ---------- ---------- ----------- ----------- --------------------------- -----------
           9001        101    17.4510     78.3810        24.5 2026-12-16T07:52:00+05:30   simulated

           9002        101    17.4530     78.3830        21.0 2026-12-16T07:56:00+05:30   simulated

           9003        102    17.4610     78.3910        18.0 2026-12-16T07:54:00+05:30   simulated
  ---------------------------------------------------------------------------------------------------

### `notifications`

  -------------------------------------------------------------------------------------------------------------------------------------------------
    notification_id     bus_id   student_id recipient_contact_id   notification_type   message       status             created_at
  ----------------- ---------- ------------ ---------------------- ------------------- ------------- ------------------ ---------------------------
               7001        101          501 PARENT-DEMO-01         approaching         Demo bus is   sent               2026-12-16T07:57:00+05:30
                                                                                       approaching                      
                                                                                       the assigned                     
                                                                                       stop.                            

               7002        102          502 PARENT-DEMO-02         delay               Demo route    pending_approval   2026-12-16T07:58:00+05:30
                                                                                       delay                            
                                                                                       reported;                        
                                                                                       awaiting                         
                                                                                       review.                          
  -------------------------------------------------------------------------------------------------------------------------------------------------

### `approvals`

  -----------------------------------------------------------------------------------------------
     approval_id   notification_id reviewer_id            decision   review_note    reviewed_at
  -------------- ----------------- ---------------------- ---------- -------------- -------------
            8001              7002 TRANSPORT-ADMIN-DEMO   pending    Awaiting       
                                                                     verification   
                                                                     of the         
                                                                     reported       
                                                                     delay.         

  -----------------------------------------------------------------------------------------------

## 4. Data rules and validation

1.  Enable SQLite foreign-key enforcement on every database connection.
2.  Latitude must be between -90 and 90; longitude must be between -180
    and 180.
3.  Speed must be zero or greater.
4.  Store timestamps in ISO 8601 format with a timezone offset.
5.  Stop order must be unique within a route.
6.  Validate in application logic that a student's pickup and drop-off
    stops belong to the student's assigned route.
7.  Only authorized transport-in-charge accounts can approve or reject
    delay and incident announcements.
8.  Delay and incident notifications must not be sent until approved.
9.  Parent accounts may access only information associated with their
    authorized student assignment.
10. Use simulated GPS records during development; never use real student
    or parent information in test data.

## 5. Prototype workflow

1.  A bus is assigned to an active route.
2.  GPS updates are stored in `gps_locations`.
3.  The application uses recent locations and route stops to estimate
    arrival times.
4.  The system creates an approaching or arrived notification when
    relevant.
5.  A reported delay or incident creates a notification with
    `pending_approval` status.
6.  The transport in-charge reviews the announcement and records a
    decision in `approvals`.
7.  Only an approved announcement can move to the sending stage.

## 6. Out of scope for this schema version

-   Authentication implementation and password storage.
-   Real GPS hardware integration.
-   A production-grade ETA prediction model.
-   Payment, attendance, or academic records.
-   Emergency response handling.

**Document status:** Initial synthetic data schema for the Day 3 design
submission.
