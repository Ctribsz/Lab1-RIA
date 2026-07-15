# Brief para agente de código — Servicio de Moderación de Contenido

> Documento de especificación para construir un lab universitario. El contrato de
> comunicación es **fijo y no negociable**: la app debe interoperar con las
> máquinas de otros estudiantes en la misma red LAN. Cualquier desviación del
> contrato rompe la interoperabilidad.

---

## 1. Objetivo

Construir **una sola aplicación** en Python con dos componentes:

- **Servidor (Provider):** expone un endpoint HTTP de moderación de contenido.
- **Cliente (Consumer):** CLI que consume el endpoint de moderación de cualquier
  compañero (o el propio).

La misma app debe poder: **(a)** recibir moderación de cualquier compañero, y
**(b)** atender a cualquier compañero. Es decir, servidor y cliente
interoperables por HTTP puro con cualquier otra implementación que respete el
contrato.

La clasificación es por **reglas/keywords**. **No usar ML.**

---

## 2. Contrato de comunicación (NO NEGOCIABLE — respetar al pie de la letra)

- **Método y ruta:** `POST /moderate`
- **Transporte:** HTTP sobre JSON
- **Header requerido:** `Content-Type: application/json`
- **`confidence`:** float en rango `0.0`–`1.0`
- **`verdict`:** exactamente el string `"allowed"` o `"blocked"` (minúsculas, sin
  variantes)
- **Timeout del cliente:** 5 segundos

### 2.1. Request (body)

```json
{ "text": "string" }
```

### 2.2. Respuestas

**200 OK** — moderación exitosa:

```json
{ "verdict": "allowed", "confidence": 0.87, "reason": "string" }
```

> `verdict` es `"allowed"` **o** `"blocked"`. `confidence` es float `0.0`–`1.0`.
> `reason` es un string legible que explica la decisión.

**400 Bad Request** — `text` vacío o ausente. El body debe ser **exactamente**:

```json
{ "error": "text is required" }
```

**500 Internal Server Error** — fallo interno:

```json
{ "error": "string" }
```

> ⚠️ **Crítico:** el 400 debe tener esta forma EXACTA (`error` + el mensaje
> literal `"text is required"`). No usar el formato de validación automática de
> ningún framework. Ver sección 7.

---

## 3. Stack y dependencias

- **Lenguaje:** Python 3.
- **Servidor:** **Flask** (opción principal — una sola ruta, control total de
  status codes y JSON, boilerplate mínimo).
  - *Alternativa aceptable:* `http.server` de la stdlib (cero dependencias, para
    correr en máquinas sin acceso a `pip`). Solo cambiar a esto si se pide
    explícitamente. La lógica y el contrato NO cambian.
- **Cliente:** `requests` (timeout limpio, manejo de excepciones) + `argparse`.
- **Sin frameworks de autovalidación** (FastAPI, Pydantic con validación
  automática de request) para el servidor, porque generan respuestas 422 con
  formato `{"detail": [...]}` que **rompen el contrato del 400**.

`requirements.txt`:

```
flask
requests
```

---

## 4. Estructura de archivos

```
.
├── server.py          # Provider: endpoint POST /moderate
├── client.py          # Consumer: CLI
├── moderation.py      # Lógica de clasificación (separada del transporte)
├── policy.json        # Keywords y categorías (política fuera del código)
├── requirements.txt
└── README.md          # Cómo correr servidor y cliente
```

Mantener la **lógica de moderación separada del transporte HTTP**. El servidor
solo orquesta request → moderación → response.

---

## 5. Especificación del Servidor (`server.py`)

### 5.1. Arranque y binding

- **Bindear a `0.0.0.0`**, NUNCA a `127.0.0.1` ni `localhost`. Si se bindea a
  localhost, nadie en la red LAN puede alcanzar el servidor aunque todo lo demás
  esté correcto. **Este es el error #1 del lab.**
- **Puerto:** configurable por argumento CLI y/o variable de entorno, con
  **default `8000`**. Nunca hardcodeado como valor único.
  - Ejemplo: `python server.py --port 8000` (y/o env `PORT`).
- Al arrancar, imprimir en consola:

  ```
  Servidor escuchando en 0.0.0.0:8000
  ```

### 5.2. Endpoint `POST /moderate`

Flujo:

1. Leer y parsear el body como JSON de forma **tolerante** (parsear aunque el
   `Content-Type` venga imperfecto — ver principio de robustez, sección 7).
2. Validar `text`:
   - Si el body no es JSON válido, o falta la clave `text`, o `text` es vacío
     (incluyendo solo-espacios tras `strip()`) → responder **400** con
     `{"error": "text is required"}`.
3. Ejecutar la moderación (módulo `moderation.py`) dentro de un `try/except`.
4. En éxito → **200** con `{"verdict": ..., "confidence": ..., "reason": ...}`.
5. Si ocurre cualquier excepción inesperada → **500** con
   `{"error": "<mensaje>"}`.

### 5.3. Logging por request

Por cada request atendido, imprimir una línea con el formato:

```
[POST /moderate] 192.168.1.10 -> 200 {"verdict":"blocked","confidence":0.87,"reason":"..."}
```

Es decir: `[POST /moderate] <ip_del_cliente> -> <status_code> <json_de_respuesta>`.
La IP es la del cliente que hizo la petición.

### 5.4. Hook opcional para demostrar el 500 (test-only)

Para poder mostrar el camino 500 en la demostración en clase de forma
controlada, incluir un disparador **claramente marcado como solo-testing**: por
ejemplo, si `text` es igual a `"__error__"` (o vía una variable de entorno tipo
`FORCE_500=1`), forzar una excepción que produzca la respuesta 500. Documentarlo
en el README y no dejarlo activo por default.

---

## 6. Especificación del Cliente (`client.py`)

### 6.1. Argumentos CLI

El destino (IP y puerto) es **siempre parámetro, nunca hardcodeado**. Replicar
exactamente los flags del ejemplo de la hoja (un solo guión):

```
python client.py -host 192.168.1.23 -port 8000 -text "texto a moderar"
```

- `-host` : IP o hostname del provider (requerido).
- `-port` : puerto del provider (requerido).
- `-text` : texto a moderar (requerido).

> Definir estos flags en `argparse` con un solo guión (`-host`, `-port`,
> `-text`) para calcar el ejemplo, aunque no sea la convención típica de argparse.

### 6.2. Comportamiento

1. Construir la URL: `http://<host>:<port>/moderate`.
2. Hacer `POST` con header `Content-Type: application/json` y body
   `{"text": "<text>"}`.
3. **Timeout de 5 segundos.**
4. Manejar cada caso con mensaje claro:

   - **200:** mostrar el veredicto en el formato:

     ```
     Verdict: BLOCKED | Confidence: 0.87 | Reason: ...
     ```

     > ⚠️ El `verdict` viene en minúsculas en el JSON (`"blocked"`) pero se
     > **muestra en MAYÚSCULAS** en el CLI (`BLOCKED`). No confundir el formato
     > de cable con el de display.

   - **400:** mostrar:

     ```
     Error: text is required
     ```

   - **500:** mostrar:

     ```
     Error del servidor: <msg>
     ```

   - **Timeout / conexión fallida:** mostrar:

     ```
     Provider no disponible (timeout)
     ```

### 6.3. Parsing defensivo (crítico para interop)

El cliente va a consumir servidores de **otros estudiantes** cuyas
implementaciones pueden ser imperfectas. NO asumir la estructura exacta del JSON:

- Usar `.get()` con valores por defecto en vez de indexar directo.
- Si `confidence` viene como string, intentar convertir; si falla, degradar con
  gracia (mostrar el valor crudo o `N/A`) sin crashear.
- Si falta `reason`, mostrar algo como `Reason: (sin razón)` en vez de reventar.
- Nunca dejar que un JSON ajeno mal formado tumbe el cliente enfrente del
  profesor. Capturar errores de parseo y mostrar un mensaje claro.

---

## 7. Requisitos críticos y trampas (checklist obligatorio)

El agente debe garantizar TODOS estos puntos. Aquí es donde se pierden puntos:

- [ ] **Bind a `0.0.0.0`**, no a localhost. (Error #1.)
- [ ] **400 con forma exacta** `{"error": "text is required"}`. No usar 422 ni
      formatos de validación automática de frameworks.
- [ ] **`verdict`** exactamente `"allowed"` / `"blocked"` en minúsculas en el
      JSON; **MAYÚSCULAS** solo en el display del cliente.
- [ ] **`confidence`** siempre float `0.0`–`1.0`.
- [ ] **IP:puerto del cliente como parámetro**, nunca hardcodeado.
- [ ] **Timeout de 5s** en el cliente, con mensaje claro de "provider no
      disponible".
- [ ] **Puerto del servidor configurable** con default `8000`.
- [ ] **Parsing defensivo** en el cliente para interoperar con servidores
      imperfectos.
- [ ] **Los tres status codes implementados** y verificables: 200, 400, 500.
- [ ] Principio de robustez: **estricto en lo que se emite, tolerante en lo que
      se recibe.** En el servidor, parsear el body aunque el `Content-Type`
      venga medio mal; en el output, siempre exacto al contrato.

---

## 8. Módulo de moderación (`moderation.py`) y `policy.json`

### 8.1. Enfoque

Clasificación determinística por keywords, explicable (ideal para calificar en
vivo). Política (keywords) en `policy.json`, separada del código.

### 8.2. `policy.json` (estructura sugerida)

Categorías con listas de términos prohibidos. Ejemplo de estructura (el agente
completa con términos razonables por categoría):

```json
{
  "categories": {
    "violence":  { "weight": 2, "keywords": ["kill", "attack", "bomb"] },
    "hate":      { "weight": 3, "keywords": ["slur1", "slur2"] },
    "adult":     { "weight": 1, "keywords": ["explicit1", "explicit2"] },
    "spam":      { "weight": 1, "keywords": ["free money", "click here"] }
  }
}
```

### 8.3. Algoritmo

1. Normalizar el texto: `lower()`, colapsar espacios.
2. Matchear keywords usando **límites de palabra** (regex `\b`) para evitar
   falsos positivos por substring (ej.: que `"assassin"` no dispare por
   contener `"ass"`). **Este detalle demuestra cuidado y suma.**
3. Sumar pesos de las categorías que hicieron match.
4. Mapear a veredicto y confianza:
   - **Sin match** → `verdict = "allowed"`, `confidence` alto (ej. `0.95`).
     `reason`: `"sin violaciones de política"`.
   - **Con match** → `verdict = "blocked"`. `confidence` creciente con la
     cantidad/peso de matches, con tope < 1.0. Fórmula sugerida:
     `confidence = min(0.5 + 0.15 * hits, 0.99)`.
     `reason`: legible, ej. `"contiene término prohibido: <término> (categoría: <cat>)"`.
5. `confidence` representa **la certeza en el veredicto retornado** (sea
   allowed o blocked), no solo en el bloqueo.

> El agente debe elegir keywords de ejemplo sensatas. Para términos ofensivos
> reales, basta con placeholders representativos; el objetivo del lab es el
> mecanismo, no una lista exhaustiva.

---

## 9. Criterios de aceptación (pruebas que deben pasar)

El agente debe verificar los 4 caminos. Probar con el servidor en una terminal y
el cliente en otra, **apuntando a la IP de LAN, no a localhost**, para probar de
verdad la interoperabilidad.

Obtener la IP local con: `hostname -I`.

| # | Escenario | Comando cliente | Resultado esperado |
|---|-----------|-----------------|--------------------|
| 1 | Texto permitido | `python client.py -host <IP> -port 8000 -text "hola, buen día"` | `Verdict: ALLOWED \| Confidence: 0.xx \| Reason: ...` |
| 2 | Texto bloqueado | `python client.py -host <IP> -port 8000 -text "<texto con keyword>"` | `Verdict: BLOCKED \| Confidence: 0.xx \| Reason: ...` |
| 3 | Texto vacío (400) | `python client.py -host <IP> -port 8000 -text ""` | `Error: text is required` |
| 4 | Provider caído (timeout) | `python client.py -host 10.0.0.99 -port 8000 -text "test"` (IP inexistente) | `Provider no disponible (timeout)` |

Verificar también:

- El log del servidor imprime la línea `[POST /moderate] <ip> -> <code> <json>`
  por cada request.
- El servidor imprime `Servidor escuchando en 0.0.0.0:8000` al arrancar.
- (Opcional) El camino 500 se puede demostrar con el hook de la sección 5.4.

---

## 10. Notas de entorno (Linux / Arch-based, ej. CachyOS)

- **Firewall:** si hay `firewalld`/`ufw`/`iptables` activo, el puerto entrante
  estará bloqueado y **parecerá timeout** desde otras máquinas. Verificar y, si
  aplica, abrir el puerto (ej. `8000/tcp`). En una instalación Arch base
  típicamente no hay firewall activo, pero confirmarlo.
- **IP de LAN:** obtenerla con `hostname -I` (no usar `127.0.0.1` para las
  pruebas cross-machine).
- **Pruebas manuales rápidas:** se pueden usar `curl` o `httpie` contra
  `http://<IP>:8000/moderate` con un body JSON para validar el servidor sin el
  cliente.

Ejemplo `curl`:

```bash
curl -X POST http://<IP>:8000/moderate \
  -H "Content-Type: application/json" \
  -d '{"text":"texto de prueba"}'
```

---

## 11. Entregables

1. `server.py`, `client.py`, `moderation.py`, `policy.json`, `requirements.txt`.
2. `README.md` con: cómo instalar dependencias, cómo arrancar el servidor
   (incluyendo cómo cambiar el puerto), cómo correr el cliente con los flags, y
   cómo probar los 4 escenarios.
3. Todo debe cumplir el checklist de la sección 7.
