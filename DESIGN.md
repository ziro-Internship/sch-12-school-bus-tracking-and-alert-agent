# Agent design (Day 5)

## Graph
```
START -> agent -> (tool call?) -> approval -> tools -> agent -> END
```
<Replace with your own diagram: draw.io, Excalidraw or Mermaid.>
# School Bus Tracking & Alert Agent
## Day 5 – Agent Design

### 1. Project Overview

The School Bus Tracking & Alert Agent is an AI-powered system designed to help parents and school transport administrators monitor school buses.

The system tracks bus locations, estimates arrival times, detects delays, and generates notifications for parents.

Important delay and incident notifications require human approval before being broadcast.

### 2. Technology Stack

- Python – Backend development
- LangGraph – Agent workflow orchestration
- Gemini API – AI-powered message generation
- SQLite – Database
- Streamlit – User interface
- GPS – Bus location tracking
- Python Faker – Synthetic data generation

### 3. Agent State

The LangGraph agent maintains the following state:

| State variable | Description |
|---|---|
| bus_id | Unique bus identifier |
| current_location | Latest bus location |
| route_id | Assigned bus route |
| estimated_arrival | Predicted arrival time |
| delay_status | Normal or delayed |
| incident_status | Incident information |
| notification_message | Generated parent notification |
| approval_status | Pending, approved or rejected |
| next_action | Next workflow action |

### 4. Agent Tools

The agent uses the following tools:

1. **GPS Location Tool** – Retrieves the latest bus location.
2. **ETA Prediction Tool** – Estimates arrival time at the next stop.
3. **Delay Detection Tool** – Identifies possible delays.
4. **Database Tool** – Reads and updates bus, route and stop information.
5. **Notification Generator** – Creates parent-friendly alert messages using Gemini.
6. **Human Approval Tool** – Requests administrator approval.
7. **Notification Delivery Tool** – Sends approved notifications.

### 5. LangGraph Workflow Diagram

```mermaid
flowchart TD
    A([Start]) --> B[Receive GPS Update]
    B --> C[Validate Bus Location]
    C --> D[Update Agent State]
    D --> E[Calculate Estimated Arrival]
    E --> F[Detect Delay or Incident]

    F --> G{Routing Decision}

    G -->|Normal| H[Update Tracking]
    G -->|Delay| I[Generate Delay Alert]
    G -->|Incident| J[Generate Incident Alert]

    I --> K[Human Approval]
    J --> K

    K --> L{Administrator Decision}

    L -->|Approved| M[Send Parent Notification]
    L -->|Rejected| N[Record Rejection]

    H --> O[Save Database Record]
    M --> O
    N --> O

    O --> P([End])
```

### 6. Routing Logic

The agent uses conditional routing to decide what happens next.

- Normal status: Update the bus tracking information.
- Delay detected: Generate a delay notification and request approval.
- Incident detected: Generate an incident notification and request approval.
- Approved: Send the notification to the relevant parents.
- Rejected: Do not send the notification and record the rejection.

### 7. Human Approval Points

Human approval is required at two important points:

**Point 1 – Delay Notification**

The transport administrator reviews the generated delay alert before it is sent to parents.

**Point 2 – Incident Notification**

The transport administrator reviews the incident information and decides whether the notification can be broadcast.

This prevents the AI agent from independently broadcasting unverified delay or incident information.

### 8. Database Integration

The SQLite database will store:

- Bus information
- Route information
- Stop information
- Student and parent reference records using synthetic data
- GPS location history
- Notification history
- Administrator approval records

### 9. Expected Workflow

1. Receive bus GPS information.
2. Validate the location.
3. Update the agent state.
4. Calculate the estimated arrival time.
5. Detect delays or incidents.
6. Generate a notification when required.
7. Request administrator approval.
8. Send approved notifications.
9. Store the final status in SQLite.

### 10. Conclusion

The School Bus Tracking & Alert Agent combines LangGraph, AI, GPS tracking and human-in-the-loop approval to improve school transportation communication.

The design prioritizes accurate tracking, timely notifications, privacy and administrator control.

**Project:** Ziro Agent Internship  
**Day:** 5 – Agent Design  
**Date:** 18 December 2026

## State
| Key | What it holds |
|---|---|
| messages | chat history |
| pending_action | a risky tool call waiting for approval |
| approved | set by a human to allow it |

## Tools
| Tool | What it does | Needs approval? |
|---|---|---|
| lookup_record | search the data | no |
| send_message | contacts a person | yes |

## Human approval points
<Which actions wait for a person, and why.>

## What the agent must never do
<e.g. make up prices, send without approval, share someone else's data.>
