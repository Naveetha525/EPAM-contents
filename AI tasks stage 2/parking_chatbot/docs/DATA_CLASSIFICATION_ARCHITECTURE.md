# Data Classification & Storage Architecture

## Overview

This document outlines the split between static and dynamic data in the parking chatbot system, following the requirement to "integrate a vector database for storing information" with proper data classification.

## Architecture Pattern

```
┌─────────────────────────────────────────────────────────────┐
│                    Parking Chatbot System                    │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────────────────┐      ┌──────────────────────┐    │
│  │   Static Data        │      │   Dynamic Data       │    │
│  │  (Vector Database)   │      │   (SQL Database)     │    │
│  │                      │      │                      │    │
│  │ • Facility Info      │      │ • Reservations      │    │
│  │ • Location Details   │      │ • Space Availability│    │
│  │ • Pricing Structure  │      │ • Working Hours     │    │
│  │ • Zone Information   │      │ • Admin Decisions   │    │
│  │ • Booking Process    │      │ • Queue Management  │    │
│  │ • Parking Details    │      │                      │    │
│  │                      │      │ (Fast Updates, ACID)│    │
│  │ (Semantic Search)    │      │ (Transaction Support)      │
│  └──────────────────────┘      └──────────────────────┘    │
│          ChromaDB                     SQLite/PostgreSQL     │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## Data Classification

### STATIC DATA (Vector Database - ChromaDB)

These data points are relatively stable and benefit from semantic search capabilities:

#### 1. **Facility Information**
- Facility name, tagline, description
- Key features and amenities
- Storage: Indexed in ChromaDB for semantic queries like "What facilities do you offer?"

#### 2. **Location & Accessibility**
- Address, GPS coordinates, landmarks
- Nearby transportation (metro, bus routes)
- Emergency access information
- Storage: Indexed for queries like "Where is your facility?" or "How do I get there?"

#### 3. **Parking Zones**
- Zone names and descriptions (Ground Floor, First Floor, Basement, etc.)
- Zone capacity
- Vehicle type compatibility
- Amenities per zone (premium, covered, EV charging, disabled access)
- Storage: Indexed for queries like "What zones do you have?" or "Where can I park my SUV?"

#### 4. **Pricing Structure** ⭐
- Hourly rates by vehicle type and zone
- Daily rates, weekly rates, monthly subscriptions
- Discount programs (senior citizen, disabled, early bird, night owl)
- Storage: Indexed for queries like "How much does parking cost?" or "What discounts are available?"
- **Calculation**: Pricing information is in the vector database; actual price calculation happens in Python using the `src/pricing.py` module

#### 5. **Booking Process**
- Step-by-step reservation instructions
- Required information for booking
- Storage: Indexed for queries like "How do I book?" or "What information do you need?"

#### 6. **Cancellation & Policies**
- Cancellation policies and deadlines
- Terms and conditions
- Storage: Indexed for legal/policy queries

---

### DYNAMIC DATA (SQL Database - SQLite/PostgreSQL)

These data points change frequently and require ACID transaction support:

#### 1. **Reservations (Active Records)**
- All current and historical reservations
- Fields: ID, name, surname, car number, vehicle type, zone, slot, price, dates/times, status
- Storage: SQL database for fast queries and transaction support
- Updates: Real-time changes when users book/modify/cancel

#### 2. **Space Availability** (Real-time)
- Current occupancy per zone
- Available slots at given times
- Storage: SQL database for fast lookups
- Updates: Updated whenever a reservation is created/modified/cancelled

#### 3. **Working Hours** (Configurable)
- Current operating hours (may vary by season, holidays, special events)
- Emergency access times
- Storage: SQL database
- Updates: Updated for holidays, special events, maintenance windows

#### 4. **Admin Decision Queue**
- Pending approvals/rejections
- Admin comments and modifications
- Decision history
- Storage: SQL database (requires transaction support)
- Updates: Atomic updates when admins make decisions

#### 5. **System State & Transactions**
- Session information
- Request queues
- State management
- Storage: SQL database for consistency

---

## Implementation Plan

### Current State (Stage 2)
- ✅ Static data: Integrated with ChromaDB through `parking_info.txt` and RAG chain
- ✅ Pricing module: `src/pricing.py` provides calculation functions
- ✅ Dynamic data: Stored through pluggable backend (`file` JSON/CSV or `sqlite`)
- ✅ Backend selector env vars: `STORAGE_BACKEND`, `STORAGE_SQLITE_PATH`
- ✅ Migration script: `scripts/migrate_to_sqlite.py` (idempotent)
- ✅ Price field: Added to ReservationData and included in storage

### Optional Next Steps (Future Enhancement)
1. **Expand SQL support**: Add PostgreSQL backend for production-scale deployments
2. **Create Dynamic Schema**:
   ```sql
   -- Reservations table with price tracking
   CREATE TABLE reservations (
       id VARCHAR(10) PRIMARY KEY,
       name VARCHAR(100),
       surname VARCHAR(100),
       car_number VARCHAR(15),
       vehicle_type VARCHAR(50),
       zone VARCHAR(50),
       parking_slot VARCHAR(10),
       price FLOAT,
       start_date DATE,
       start_time TIME,
       end_date DATE,
       end_time TIME,
       submitted_at TIMESTAMP,
       status VARCHAR(20),
       created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
       updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
   );

   -- Space availability table
   CREATE TABLE space_availability (
       id SERIAL PRIMARY KEY,
       zone VARCHAR(50),
       slot VARCHAR(10),
       is_available BOOLEAN,
       last_updated TIMESTAMP,
       UNIQUE(zone, slot)
   );

   -- Working hours table
   CREATE TABLE working_hours (
       id SERIAL PRIMARY KEY,
       day_of_week VARCHAR(10),
       open_time TIME,
       close_time TIME,
       special_date DATE,
       last_updated TIMESTAMP
   );

   -- Admin decision queue
   CREATE TABLE admin_decisions (
       id SERIAL PRIMARY KEY,
       reservation_id VARCHAR(10),
       admin_id VARCHAR(20),
       decision VARCHAR(20), -- 'approved', 'rejected', 'needs_modification'
       comments TEXT,
       decided_at TIMESTAMP,
       created_at TIMESTAMP
   );
   ```

3. **Create Dynamic Data API**:
   - Endpoint to get real-time availability
   - Endpoint to check/update working hours
   - Endpoint to manage admin queue

4. **Vectorize Static Data**: Ensure all static data is properly embedded in ChromaDB
   - Facility descriptions
   - Pricing information with detailed breakdowns
   - Zone characteristics
   - Booking process steps

---

## Data Flow Examples

### Example 1: User Query About Pricing
```
User: "How much does parking cost?"
↓
Chatbot RAG Chain:
  1. Query ChromaDB with embedding for "pricing"
  2. Retrieve static pricing structure
  3. Display pricing tiers and discounts
  4. When user makes reservation:
     - Use pricing.py module to calculate actual price
     - Store in SQL database (dynamic)
```

### Example 2: Reservation Workflow
```
User: "I want to book a parking space for 3 hours in Zone A"
↓
1. Query ChromaDB (static data):
   - Confirm Zone A availability options
   - Get hourly rates for Zone A
↓
2. Use pricing.py to calculate: 3 hours × ₹210 = ₹630
↓
3. Save to SQL database (dynamic data):
   - Insert reservation record with price=630
   - Update space_availability table
   - Add to admin_decisions queue
↓
4. Confirmation message includes calculated price
```

### Example 3: Admin Reviews Reservation
```
Admin receives pending reservation in queue (from SQL)
↓
1. Displays all details including calculated price
2. Can approve/reject/modify
3. Modification triggers price recalculation
4. Update SQL database atomically
```

---

## Benefits of This Architecture

| Aspect | Static (Vector DB) | Dynamic (SQL DB) |
|--------|-------------------|-----------------|
| **Search** | Fast semantic search ("What parking...?") | Fast indexed lookup by ID |
| **Update** | Rarely updated | Frequent updates required |
| **Consistency** | High (rarely changes) | ACID transactions |
| **Scalability** | Good for large documents | Good for high transaction volume |
| **Example** | "Tell me about your facility" | "Book me a space now" |

---

## Files Reference

- **Data Classification**: `data/data_classification.json`
- **Pricing Calculation**: `src/pricing.py`
- **Reservation Model**: `src/reservation.py` (includes price field)
- **Storage Layer**: `src/storage.py` (includes price in CSV_FIELDS)
- **RAG Integration**: `src/rag.py` (queries ChromaDB for static data)
- **Chatbot**: `app.py` (uses both static data from ChromaDB and pricing module)

---

## Migration Guide

To migrate dynamic file data into SQLite:

1. Run migration script: `python scripts/migrate_to_sqlite.py`
2. Enable SQLite backend:
   - `STORAGE_BACKEND=sqlite`
   - `STORAGE_SQLITE_PATH=./data/reservations/reservations.db`
3. Start app/API normally; dynamic persistence routes through SQLite.

---

End of Architecture Document
