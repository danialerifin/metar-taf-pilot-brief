# METAR/TAF Pilot Brief – Full Stack Aviation Dashboard

A production-quality full-stack application for analyzing aviation weather data (METAR and TAF reports) with comprehensive risk assessment capabilities.

## 🛠️ Technologies Used

### Frontend
- **Next.js 14** (App Router)
- **TypeScript**
- **Tailwind CSS**
- **Axios** (HTTP client)
- **Prisma** (ORM for PostgreSQL)

### Backend
- **FastAPI** (Python web framework)
- **Uvicorn** (ASGI server)
- **PostgreSQL 15** (Database)

### Infrastructure
- **Docker & Docker Compose** (Containerization and orchestration)

## 📁 Project Structure

```
METAR-TAF-PilotBrief/
├── frontend/
│   ├── app/
│   │   ├── layout.tsx
│   │   ├── page.tsx
│   │   ├── dashboard/
│   │   │   └── page.tsx
│   │   ├── metar/
│   │   │   ├── page.tsx
│   │   │   └── MetarUpload.tsx
│   │   ├── taf/
│   │   │   ├── page.tsx
│   │   │   └── TafUpload.tsx
│   │   └── risk/
│   │       ├── page.tsx
│   │       └── RiskResult.tsx
│   ├── components/
│   │   ├── Navbar.tsx
│   │   ├── Sidebar.tsx
│   │   ├── FileUpload.tsx
│   │   ├── ResultCard.tsx
│   │   └── LoadingSpinner.tsx
│   ├── lib/
│   │   └── api.ts
│   ├── prisma/
│   │   └── schema.prisma
│   ├── package.json
│   ├── tsconfig.json
│   ├── tailwind.config.js
│   └── Dockerfile
├── backend/
│   ├── main.py
│   ├── routers/
│   │   ├── metar.py
│   │   ├── taf.py
│   │   └── risk.py
│   ├── core/
│   │   └── aviation_logic/
│   │       ├── parser_stub.py
│   │       ├── risk_engine_stub.py
│   │       └── crosswind_stub.py
│   ├── models/
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

## 🚀 Quick Start with Docker

### Prerequisites
- Docker Desktop (or Docker Engine + Docker Compose)
- Git

### Running the Application

1. **Clone the repository** (if not already done):
   ```bash
   git clone <repository-url>
   cd METAR-TAF-PilotBrief
   ```

2. **Build and start all services**:
   ```bash
   docker-compose up --build
   ```

3. **Access the application**:
   - **Frontend**: http://localhost:3000
   - **Backend API**: http://localhost:8000
   - **API Docs**: http://localhost:8000/docs

4. **Stop the services**:
   ```bash
   docker-compose down
   ```

5. **Stop and remove volumes** (clean slate):
   ```bash
   docker-compose down -v
   ```

## 🏗️ Development Environment Setup

### Frontend Development (Without Docker)

1. **Navigate to frontend directory**:
   ```bash
   cd frontend
   ```

2. **Install dependencies**:
   ```bash
   npm install
   ```

3. **Set up environment variables**:
   Create a `.env.local` file:
   ```env
   NEXT_PUBLIC_API_URL=http://localhost:8000
   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/pilotbrief
   ```

4. **Run Prisma migrations** (if using database):
   ```bash
   npx prisma generate
   npx prisma migrate dev
   ```

5. **Start development server**:
   ```bash
   npm run dev
   ```

### Backend Development (Without Docker)

1. **Navigate to backend directory**:
   ```bash
   cd backend
   ```

2. **Create virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**:
   Create a `.env` file:
   ```env
   DATABASE_URL=postgresql://postgres:postgres@localhost:5432/pilotbrief
   ```

5. **Start development server**:
   ```bash
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

## 📊 Database Schema

The application uses PostgreSQL with Prisma ORM. The schema includes:

### User Model
- `id`: Unique identifier (CUID)
- `email`: Unique email address
- `createdAt`: Timestamp

### Analysis Model
- `id`: Unique identifier (CUID)
- `metarText`: METAR report text
- `tafText`: TAF forecast text
- `riskJson`: Risk assessment JSON
- `createdAt`: Timestamp

## 🔄 Request Flow

```
┌─────────────┐
│   Browser   │
└──────┬──────┘
       │
       │ HTTP Request
       ▼
┌─────────────────┐
│  Next.js App    │
│  (Frontend)     │
│  Port: 3000     │
└──────┬──────────┘
       │
       │ API Call (axios)
       ▼
┌─────────────────┐
│   FastAPI       │
│   (Backend)     │
│   Port: 8000    │
└──────┬──────────┘
       │
       │ Business Logic
       ▼
┌─────────────────────────┐
│  Aviation Logic Stubs   │
│  - parser_stub.py       │
│  - risk_engine_stub.py  │
│  - crosswind_stub.py    │
└──────┬──────────────────┘
       │
       │ (Future: Database)
       ▼
┌─────────────────┐
│   PostgreSQL    │
│   Port: 5432    │
└─────────────────┘
```

## 🧩 API Endpoints

### METAR Endpoints
- `POST /metar/upload` - Upload and parse METAR file
  - **Request**: Multipart form data with file
  - **Response**: `{ "filename": "...", "parsed_metar": {...} }`

### TAF Endpoints
- `POST /taf/upload` - Upload and parse TAF file
  - **Request**: Multipart form data with file
  - **Response**: `{ "filename": "...", "parsed_taf": {...} }`

### Risk Endpoints
- `GET /risk/compute` - Compute risk assessment
  - **Response**: 
    ```json
    {
      "overall_risk": "yellow",
      "details": {
        "visibility": "green",
        "wind": "yellow",
        "cloud": "green"
      }
    }
    ```

## 🔧 Aviation Logic Location

All aviation-specific logic stubs are located in:
```
backend/core/aviation_logic/
├── parser_stub.py      # METAR/TAF parsing placeholders
├── risk_engine_stub.py # Risk computation placeholders
└── crosswind_stub.py   # Crosswind calculation placeholders
```

## 🔄 Replacing Stubs with Real Algorithms

### Step 1: Implement METAR/TAF Parser
Edit `backend/core/aviation_logic/parser_stub.py`:
- Replace `parse_metar()` with actual METAR parsing logic
- Replace `parse_taf()` with actual TAF parsing logic
- Return structured dictionaries with real parsed data

### Step 2: Implement Risk Engine
Edit `backend/core/aviation_logic/risk_engine_stub.py`:
- Replace `compute_risk()` with actual risk assessment logic
- Use parsed METAR/TAF data to compute risk levels
- Return comprehensive risk analysis

### Step 3: Implement Crosswind Calculator
Edit `backend/core/aviation_logic/crosswind_stub.py`:
- Replace `crosswind_component()` with actual crosswind calculation
- Use wind direction, wind speed, and runway direction
- Return calculated crosswind component

### Step 4: Update Routers
Modify `backend/routers/risk.py` to:
- Accept METAR and TAF data as parameters
- Call real risk computation functions
- Return detailed risk assessments

## 🎨 Frontend Features

- **Dashboard**: Main navigation hub with quick links
- **METAR Upload**: Drag-and-drop file upload with parsing feedback
- **TAF Upload**: Drag-and-drop file upload with parsing feedback
- **Risk Analysis**: Color-coded risk assessment display
- **Responsive Design**: Mobile-friendly Tailwind CSS styling
- **Loading States**: Spinner components for async operations
- **Error Handling**: User-friendly error messages

## 📝 Environment Variables

### Frontend (.env.local)
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/pilotbrief
```

### Backend (.env)
```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/pilotbrief
```

## 🐛 Troubleshooting

### Port Already in Use
If ports 3000, 8000, or 5432 are already in use:
1. Stop the conflicting service
2. Or modify ports in `docker-compose.yml`

### Database Connection Issues
- Ensure PostgreSQL container is healthy: `docker-compose ps`
- Check database credentials in environment variables
- Verify DATABASE_URL format

### Frontend Can't Reach Backend
- Verify `NEXT_PUBLIC_API_URL` in frontend `.env.local`
- Check CORS settings in `backend/main.py`
- Ensure backend is running on port 8000

## 📚 Next Steps

1. **Implement Real Parsing**: Replace parser stubs with actual METAR/TAF parsers
2. **Add Authentication**: Implement user authentication and authorization
3. **Database Integration**: Connect Prisma models to backend endpoints
4. **Real Risk Engine**: Implement comprehensive risk assessment algorithms
5. **Historical Data**: Add ability to store and retrieve past analyses
6. **Export Features**: Add PDF/CSV export for risk reports
7. **Real-time Updates**: Implement WebSocket for live weather updates

## 📄 License

This project is a scaffold for aviation weather analysis. Replace placeholder logic with production-ready algorithms before deployment.

---

**Note**: This is a scaffold project with placeholder aviation logic. All parsing and risk computation functions return placeholder data. Implement real algorithms before production use.

