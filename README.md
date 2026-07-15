# Servicio de Moderacion de Contenido

Aplicacion Python con dos componentes:

- `server.py`: provider HTTP con `POST /moderate`.
- `client.py`: consumer CLI compatible con cualquier provider del lab.

La moderacion es deterministica por reglas y keywords. No usa ML.

## Instalacion

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Ejecutar Servidor

Puerto default: `8000`.

```bash
python server.py --port 8000
```

Tambien se puede usar la variable de entorno `PORT`:

```bash
PORT=8001 python server.py
```

El servidor siempre bindea a `0.0.0.0` para que otras maquinas en la LAN puedan conectarse. Al iniciar imprime:

```text
Servidor escuchando en 0.0.0.0:8000
```

## Ejecutar Cliente

Obtener la IP local con:

```bash
hostname -I
```

Usar esa IP en el cliente, no `localhost`, para probar interoperabilidad real en LAN.

```bash
python client.py -host <IP> -port 8000 -text "hola, buen dia"
```

## Contrato HTTP

- Metodo y ruta: `POST /moderate`
- Header: `Content-Type: application/json`
- Body: `{ "text": "string" }`
- Exito: `{ "verdict": "allowed|blocked", "confidence": 0.0-1.0, "reason": "string" }`
- Error 400 exacto: `{ "error": "text is required" }`
- Timeout del cliente: 5 segundos

## Pruebas Manuales

Con el servidor corriendo en una terminal:

```bash
python server.py --port 8000
```

En otra terminal, reemplazar `<IP>` por la IP obtenida con `hostname -I`.

### 1. Texto permitido

```bash
python client.py -host <IP> -port 8000 -text "hola, buen dia"
```

Salida esperada:

```text
Verdict: ALLOWED | Confidence: 0.95 | Reason: sin violaciones de politica
```

### 2. Texto bloqueado

```bash
python client.py -host <IP> -port 8000 -text "hay una bomba"
```

Salida esperada:

```text
Verdict: BLOCKED | Confidence: 0.80 | Reason: contiene termino prohibido: bomba (categoria: violence)
```

### 3. Texto vacio

```bash
python client.py -host <IP> -port 8000 -text ""
```

Salida esperada:

```text
Error: text is required
```

### 4. Provider caido o no disponible

```bash
python client.py -host 10.0.0.99 -port 8000 -text "test"
```

Salida esperada:

```text
Provider no disponible (timeout)
```

### 5. Camino 500 controlado

El hook de error esta desactivado por defecto. Para activarlo solo en pruebas:

```bash
ENABLE_TEST_500=1 python server.py --port 8000
```

Luego ejecutar:

```bash
python client.py -host <IP> -port 8000 -text "__error__"
```

Salida esperada:

```text
Error del servidor: forced test error
```

## Logs Del Servidor

Por cada request a `/moderate`, el servidor imprime:

```text
[POST /moderate] <ip_cliente> -> <status_code> <json_de_respuesta>
```

Ejemplo:

```text
[POST /moderate] 192.168.1.10 -> 200 {"verdict":"blocked","confidence":0.8,"reason":"contiene termino prohibido: bomba (categoria: violence)"}
```
