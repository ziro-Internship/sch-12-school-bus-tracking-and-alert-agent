
# Data Card (Day 4)

- **What:** This dataset represents a fictional School Bus Tracking & Alert System. It contains information about buses, routes, stops, students, GPS locations, notifications, and transport approvals. It is designed for testing bus tracking and parent alert workflows.

- **How made:** Generated using `scripts/generate_synthetic_data.py` with Python Faker (`en_IN`), Python Random, and seed 42. Pandas was used to create CSV files. Gemini API can optionally generate fictional notification messages. When Gemini is unavailable, predefined templates are used.

- **LLM prompt (if used):** "Write one short, professional school bus delay notification. Bus ID: BUS001. Delay: 15 minutes. Use fictional information only."

- **Rows:**
  - buses.csv: 10
  - routes.csv: 10
  - stops.csv: 30
  - students.csv: 100
  - gps_locations.csv: 100
  - notifications.csv: 20
  - approvals.csv: 20
  - **Total: 290 records**

- **Real data?** No. Every name, number, student record, bus record, and GPS coordinate is synthetic. No real student, parent, or driver information is included.

- **Known gaps:**
  - GPS coordinates are randomly generated and do not represent actual bus movements.
  - Real-time GPS device integration is not included.
  - Actual road traffic and travel times are not considered.
  - Student pickup and drop-off events are simulated.
  - Notification delivery is not connected to real SMS or WhatsApp services.
  - Transport fees and fuel costs are fictional estimates.
  - Real school transport data may contain additional operational fields.

- **Purpose:** To test bus tracking, route management, GPS monitoring, ETA workflows, parent notifications, and transport-in-charge approval processes.
