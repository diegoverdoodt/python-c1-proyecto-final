# Documentación Técnica y Guía de Uso — OdontoCare

## 1. Visión General y Arquitectura

**OdontoCare** es un sistema distribuido de gestión de clínicas dentales basado en **dos microservicios desacoplados** desarrollados en Python con Flask, SQLAlchemy (SQLite) y autenticación JWT:

| Microservicio | Puerto | Responsabilidad | Base de Datos | 
| ----- | ----- | ----- | ----- | 
| **`users_service`** | `5001` | Autenticación JWT, gestión de usuarios, doctores, pacientes, centros médicos y análisis de nombres/apellidos. | `/app/data/users_service.db` | 
| **`citas_service`** | `5002` | Agendamiento, consulta filtrada por rol y cancelación de citas médicas. | `/app/data/citas_service.db` | 

### Principios clave del diseño

* **Sin bases de datos compartidas:** `citas_service` nunca accede a la base de datos de `users_service`; todas las validaciones de existencia y estado (`ACTIVO`/`INACTIVO`) se realizan mediante peticiones REST internas (`http://users_service:5001`).

* **Validación estricta con `jsonschema`:** todos los endpoints `POST` validan el esquema JSON antes de ejecutar lógica de negocio.

* **Seguridad sin dependencias externas adicionales:** las contraseñas se almacenan hasheadas con `PBKDF2-HMAC-SHA256` + *salt* aleatorio (librería estándar `hashlib` y `hmac`) y la autorización se gestiona mediante tokens **JWT (`HS256`)**.

* **Análisis y normalización de nombres:** `name_analyzer.py` limpia espacios, capitaliza correctamente respetando partículas (`de`, `del`, `la`, etc.), separa nombre y apellido si es necesario y genera `nombre_completo` e `iniciales`.

* **Carga inicial desde cliente externo (`carga_inicial.py`):** ningún servidor recibe el archivo CSV. El script cliente lee `data/datos.csv` con `pandas` y envía los registros en JSON uno por uno vía REST.

## 2. Roles y Reglas de Negocio

### Matriz de permisos por rol
| Funcionalidad | `admin` | `secretaria` | `medico` | `paciente` |
| :--- | :---: | :---: | :---: | :---: |
| Crear usuarios (`admin`/`secretaria`), doctores, pacientes y centros | ✅ | ❌ | ❌ | ❌ |
| Ver análisis de nombres/apellidos (`GET /admin/usuarios/analisis`) | ✅ | ❌ | ❌ | ❌ |
| Listar/ver doctores y centros médicos | ✅ | ✅ | ✅ | ✅ |
| Listar pacientes | ✅ | ✅ | ✅ | ❌ |
| Ver detalle de un paciente | ✅ | ✅ | ✅ | Solo el propio perfil |
| Agendar cita (`POST /citas`) | ✅ | ✅ | ❌ | ✅ |
| Listar citas (`GET /citas`) | Todas (con filtros) | Todas (filtro por `fecha`) | Solo sus citas | Solo sus citas |
| Cancelar cita (`PUT /citas/<id>`) | ✅ | ✅ | ❌ | ❌ |

### Reglas de negocio implementadas

1. **Estado `ACTIVO` / `INACTIVO` en doctores y pacientes:** no se permite agendar una cita si el doctor o el paciente están en estado `INACTIVO` (devuelve `409 Conflict`).

2. **Prevención de doble reserva:** un mismo doctor no puede tener dos citas activas (no canceladas) en la misma fecha y hora (`409 Conflict`).

3. **Liberación de horario al cancelar:** si una cita se cancela (`estado = "Cancelada"`), ese horario vuelve a quedar disponible para el doctor.

4. **Prevención de doble cancelación:** intentar cancelar una cita ya cancelada devuelve `409 Conflict`.

5. **Teléfono obligatorio en centros médicos:** todo centro médico requiere `nombre`, `direccion` y `telefono`.

## 3. Despliegue y Ejecución con Docker

### Requisitos previos

* Tener instalado **Docker** y **Docker Compose** (por ejemplo, mediante Docker Desktop).
* Situarse en la carpeta raíz del proyecto, donde se encuentra el archivo `docker-compose.yml`.

### Montar y arrancar los contenedores

Para construir las imágenes de ambos microservicios (`users_service` y `citas_service`) y levantarlos en segundo plano:

```bash
docker compose up --build -d
```

Si modificas dependencias en `requirements.txt` y necesitas reconstruir sin caché:

```bash
docker compose build --no-cache
docker compose up -d
```

### Verificar que los contenedores están funcionando

1. Comprueba el estado de los contenedores (deben aparecer como `Up` / `healthy`):

```bash
docker compose ps
```

2. Verifica los endpoints de salud de ambos microservicios:

```bash
curl http://localhost:5001/health
curl http://localhost:5002/health
```

### Poblar la base de datos (Carga inicial)

Una vez levantados los contenedores, ejecuta el cliente externo para cargar los usuarios, doctores, pacientes, clínicas y citas iniciales desde `data/datos.csv`:

La `carga_inicial` se realiza en `docker-compose.yml` y se ejecuta automáticamente al levantar los contenedores. Puedes ver su salida con `docker logs -f odontocare_carga_inicial`.

### Ver logs en tiempo real

Para observar la comunicación REST entre `citas_service` y `users_service` o depurar cualquier error:

```bash
# Logs de todos los servicios
docker compose logs -f

# Logs de un servicio concreto
docker logs -f odontocare_users
docker logs -f odontocare_citas
```

### Ejecutar las pruebas automatizadas

```bash
pytest -v
```

### Detener y limpiar los contenedores

* **Detener sin borrar contenedores ni datos:**
  ```bash
  docker compose stop
  ```
* **Detener y eliminar contenedores (mantiene las bases de datos en los volúmenes):**
  ```bash
  docker compose down
  ```
* **Detener, eliminar contenedores y borrar los volúmenes de SQLite (reinicio limpio desde cero):**
  ```bash
  docker compose down -v
  ```

## 4. Catálogo Completo de Endpoints

### A. Microservicio `users_service` (`http://localhost:5001`)

| Método | Ruta | Roles permitidos | Descripción | Códigos HTTP |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health` | Público | Comprueba el estado del servicio. | `200` |
| `POST` | `/auth/login` | Público | Inicia sesión y devuelve el `access_token` JWT. | `200`, `400`, `401` |
| `POST` | `/auth/logout` | Público | Cierra sesión y revoca el `access_token` JWT. | `200` |
| `POST` | `/admin/usuario` | `admin` | Crea un usuario `admin` o `secretaria`. | `201`, `400`, `401`, `403`, `409` |
| `GET` | `/admin/usuarios/analisis` | `admin` | Devuelve nombre, apellido, nombre completo e iniciales de todos los usuarios. | `200`, `401`, `403` |
| `POST` | `/admin/doctores` | `admin`, `secretaria` | Crea un usuario `medico` y su perfil de doctor (`estado`: `ACTIVO`/`INACTIVO`). | `201`, `400`, `401`, `403`, `409` |
| `GET` | `/admin/doctores` | Todos | Lista doctores paginados. Filtros: `?especialidad=...&estado=ACTIVO&page=1&per_page=10`. | `200`, `400`, `401` |
| `GET` | `/admin/doctores/<id>` | Todos | Obtiene el detalle de un doctor por ID. | `200`, `401`, `404` |
| `POST` | `/admin/pacientes` | `admin` | Crea un usuario `paciente` y su perfil (`estado`: `ACTIVO`/`INACTIVO`). | `201`, `400`, `401`, `403`, `409` |
| `GET` | `/admin/pacientes` | `admin`, `secretaria`, `medico` | Lista pacientes paginados. Filtros: `?estado=ACTIVO&page=1&per_page=10`. | `200`, `400`, `401`, `403` |
| `GET` | `/admin/pacientes/<id>` | `admin`, `secretaria`, `medico`, `paciente` (solo su propio ID) | Obtiene el detalle de un paciente por ID. | `200`, `401`, `403`, `404` |
| `POST` | `/admin/centros` | `admin` | Crea un centro médico con `nombre`, `direccion` y `telefono`. | `201`, `400`, `401`, `403` |
| `GET` | `/admin/centros` | Todos | Lista centros médicos paginados (`?page=1&per_page=10`). | `200`, `400`, `401` |
| `GET` | `/admin/centros/<id>` | Todos | Obtiene el detalle de un centro médico por ID. | `200`, `401`, `404` |

### B. Microservicio `citas_service` (`http://localhost:5002`)

| Método | Ruta | Roles permitidos | Descripción | Códigos HTTP | 
| ----- | ----- | ----- | ----- | ----- | 
| `GET` | `/health` | Público | Comprueba el estado del servicio. | `200` | 
| `POST` | `/citas` | `admin`, `paciente` | Agenda una cita validando doctor, centro y paciente por REST contra `users_service`. | `201`, `400`, `401`, `403`, `404`, `409` | 
| `GET` | `/citas` | Todos | Lista citas según el rol. Filtros para `admin`: `?id_doctor=1&id_centro=1&id_paciente=1&estado=Programada&fecha=YYYY-MM-DD`. Para `secretaria`: `?fecha=YYYY-MM-DD`. | `200`, `400`, `401` | 
| `PUT` | `/citas/<id>` | `admin`, `secretaria` | Cancela una cita cambiando su estado a `"Cancelada"`. | `200`, `401`, `403`, `404`, `409` | 

## 5. Guía Paso a Paso para Ejecutar en Postman

### Paso 1: Configurar la Colección y Variables

1. Crea una nueva **Collection** en Postman llamada `OdontoCare`.

2. Abre la colección y ve a la pestaña **Variables**. Añade:

   * `users_url` = `http://localhost:5001`

   * `citas_url` = `http://localhost:5002`

   * `jwt_token` = *(déjala vacía)*

3. En la misma colección, ve a la pestaña **Authorization**:

   * **Auth Type:** `Bearer Token`

   * **Token:** `{{jwt_token}}`

4. Guarda la colección (`Ctrl + S` / `Cmd + S`). Todas las peticiones dentro heredarán automáticamente este token.

### Paso 2: Petición de Login con guardado automático del Token

1. Crea la petición `POST {{users_url}}/auth/login`.

2. En **Authorization**, selecciona **No Auth**.

3. En **Body** → **raw** → **JSON**, pega:

   ```json
   {
     "username": "admin_clinica",
     "password": "Admin1234!"
   }
   ```

4. En **Scripts** → **After response**, pega:

   ```javascript
   const jsonData = pm.response.json();

   if (pm.response.code === 200 && jsonData.access_token) {
       pm.environment.set("jwt_token", jsonData.access_token);
   }
   ```

5. Pulsa **Send**. Deberías recibir `200 OK` y la variable `jwt_token` quedará actualizada automáticamente.

### Paso 3: Ejemplos listos para copiar y pegar en Postman

#### 1. Crear Centro Médico (`POST {{users_url}}/admin/centros`)

```json
{
  "nombre": "Clinica Central",
  "direccion": "Paseo de la Castellana 100",
  "telefono": "910112233"
}
```

#### 2. Crear Doctor (`POST {{users_url}}/admin/doctores`)

```json
{
  "nombre": "laura",
  "apellido": "garcia",
  "especialidad": "Ortodoncia",
  "estado": "ACTIVO",
  "username": "dr_garcia_demo",
  "password": "DocPass123!"
}
```

#### 3. Crear Paciente (`POST {{users_url}}/admin/pacientes`)

```json
{
  "nombre": "carlos",
  "apellido": "lopez",
  "telefono": "600112233",
  "estado": "ACTIVO",
  "username": "pac_lopez_demo",
  "password": "PacPass123!"
}
```

#### 4. Consultar Análisis de Nombres (`GET {{users_url}}/admin/usuarios/analisis`)

* Sin cuerpo JSON. Devuelve `200 OK` con `nombre`, `apellido`, `nombre_completo` e `iniciales`.

#### 5. Agendar Cita (`POST {{citas_url}}/citas`)

```json
{
  "fecha": "2026-12-20T10:30:00",
  "motivo": "Revision general y limpieza",
  "id_paciente": 1,
  "id_doctor": 1,
  "id_centro": 1
}
```

* **Prueba de doble reserva:** vuelve a pulsar **Send** con exactamente el mismo JSON → devolverá `409 Conflict`.

#### 6. Listar Citas Filtradas (`GET {{citas_url}}/citas?fecha=2026-12-20&estado=Programada`)

* Sin cuerpo JSON. Devuelve `200 OK` con el listado filtrado.

#### 7. Cancelar Cita (`PUT {{citas_url}}/citas/1`)

* Sin cuerpo JSON. Devuelve `200 OK` con `"estado": "Cancelada"`.

* Si repites la petición → devolverá `409 Conflict` (`La cita ya se encuentra cancelada`).
