# Cyber-HydroVolt — Frontend

Interfaz React + Vite del prototipo académico Cyber-HydroVolt. Consume la API
FastAPI del repositorio (`backend/`, prefijo `/api/v1`).

## Requisitos

- Node.js 20 o superior (probado con Node 24 y npm 11).
- Backend FastAPI en ejecución (por defecto en `http://localhost:8000`).

## Configuración

1. Copia `.env.example` a `.env` y ajusta la URL si el backend no está en el
   puerto 8000:

   ```env
   VITE_API_BASE_URL=http://localhost:8000/api/v1
   ```

2. Instala dependencias y arranca el servidor de desarrollo:

   ```bash
   npm install
   npm run dev
   ```

3. Compilación y lint:

   ```bash
   npm run build
   npm run lint
   ```

## Integración con la API

- `src/api/client.js`: cliente `fetch`, URL base, JWT en `sessionStorage` y
  normalización del error `{ "error": { code, message, details, request_id } }`.
- `src/api/auth.js`: `POST /auth/token` (AUTH-01) y `GET /auth/me` (AUTH-02).
- `src/api/users.js`: `GET /users` (USER-01) y `POST /users` (USER-02).
- `src/context/AuthContext.jsx`: sesión real, restauración del token al
  recargar y cierre de sesión local.

El login usa `username` y `password`, igual que el backend. Los roles del
backend se traducen a los perfiles de la interfaz:

| Backend     | Interfaz  | Nota                                                        |
| ----------- | --------- | ----------------------------------------------------------- |
| `admin`     | ADMIN     | Único rol que lista y gestiona usuarios.                    |
| `admin_tic` | ANALISTA  | Sólo lectura; su matriz detallada sigue pendiente.          |
| `operator`  | OPERADOR  | Perfil operativo.                                           |

## Alcance actual

La autenticación y la pantalla **Usuarios y roles** consultan la API real. Las
pantallas de monitoreo, ciberseguridad, alertas, IA y reportes conservan datos
simulados de la maqueta y todavía no leen sus endpoints. El detector de
anomalías del backend es mediana/MAD; no hay un modelo de machine learning
entrenado.

## Créditos de la plantilla

Plantilla React + Vite con Oxlint. El plugin oficial de React usa Oxc
(`@vitejs/plugin-react`).
