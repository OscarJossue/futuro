# Navegare D Tech CRM

CRM en Django diseñado específicamente para **Navegare D Tech**, enfocado únicamente en dos procesos operativos:

1. **Contratos digitales**: creación, envío por correo mediante enlace único, revisión del cliente, carga privada de cédula frontal, cédula posterior y fotografía personal a la altura del pecho, firma electrónica y PDF final.
2. **Instalaciones**: programación de la visita, asignación a un técnico, correo automático de asignación y recordatorio previo a la instalación.

Toda la interfaz visible está en español y utiliza la identidad azul marino, azul eléctrico, verde fibra y blanco.

## Funcionalidad incluida

### Contratos

- Numeración automática `NAV-AÑO-00001` configurable desde Empresa.
- Clientes como registro de apoyo; no aparecen como módulo principal del menú.
- Plan, velocidad, mensualidad, costo de instalación, equipo, dirección y referencia.
- Borrador o contrato listo para enviar.
- Enlace público único y personal sin necesidad de iniciar sesión.
- Registro de fecha de envío, apertura, carga documental y firma.
- Carga obligatoria de:
  - cédula frontal;
  - cédula posterior;
  - fotografía personal a la altura del pecho.
- Archivos guardados en `private_media`, sin URL pública directa.
- Firma dibujada con mouse o pantalla táctil.
- Registro de nombre, IP, navegador, fecha de consentimiento y hash SHA-256 de integridad.
- PDF en español antes y después de la firma.
- Copia final firmada enviada automáticamente al cliente.
- Acceso interno protegido para visualizar las fotografías.

### Instalaciones

- Solo permite programar contratos firmados.
- Un contrato puede tener una única instalación activa.
- Registro de técnicos con nombre, correo y teléfono.
- Fecha, hora, técnico, estado e indicaciones.
- Estados: Pendiente, Asignada, En camino, En instalación, Completada y Cancelada.
- Correo al técnico al crear o cambiar una asignación.
- Botón para enviar recordatorio manual.
- Comando automático para recordar instalaciones del día siguiente.

## Requisitos

- Python 3.12 o superior.
- PostgreSQL 17 recomendado para producción.
- Para desarrollo puede utilizarse SQLite.

## Instalación local rápida con SQLite

Desde la raíz del proyecto:

```bash
python -m venv venv
```

En Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
$env:DJANGO_SETTINGS_MODULE="config.settings.local"
$env:USE_SQLITE="True"
cd backend
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

En Linux/macOS:

```bash
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
export DJANGO_SETTINGS_MODULE=config.settings.local
export USE_SQLITE=True
cd backend
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Abre `http://127.0.0.1:8000/` e inicia sesión con el superusuario.

## Clave para cifrar SMTP

La contraseña SMTP se almacena cifrada. Genera una clave Fernet antes de guardar la configuración de correo:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Copia el resultado en `FIELD_ENCRYPTION_KEY` dentro de `.env`.

## Configuración inicial recomendada

1. Ingresa al CRM.
2. Ve a **Configuración → Empresa** y completa razón social, RUC, dirección, teléfono, correo y términos del servicio.
3. Ve a **Configuración → Correo SMTP** y configura el servidor de salida.
4. Envía un correo de prueba.
5. Desde **Contratos**, crea un cliente y luego un contrato.
6. Guarda el contrato como **Listo para enviar** y utiliza **Enviar para firma**.
7. Después de la firma, utiliza **Programar instalación**.
8. Crea o selecciona al técnico y guarda la asignación.

## Recordatorios automáticos

Para ejecutar manualmente el recordatorio de instalaciones programadas para mañana:

```bash
python manage.py send_installation_reminders
```

En un VPS puedes ejecutarlo diariamente con cron, por ejemplo a las 18:00:

```cron
0 18 * * * /var/www/navegare_crm/venv/bin/python /var/www/navegare_crm/backend/manage.py send_installation_reminders
```

El `docker-compose.yml` incluido también incorpora un servicio `recordatorios` que ejecuta el comando una vez al día.

## Docker

1. Copia `.env.example` a `.env`.
2. Cambia `SECRET_KEY`, credenciales PostgreSQL y `FIELD_ENCRYPTION_KEY`.
3. Ejecuta:

```bash
docker compose up --build
```

Luego crea el usuario administrador:

```bash
docker compose exec web python manage.py createsuperuser
```

## Producción

Usa `DJANGO_SETTINGS_MODULE=config.settings.production` y configura obligatoriamente:

- `SECRET_KEY` segura;
- `ALLOWED_HOSTS`;
- `CSRF_TRUSTED_ORIGINS` con HTTPS;
- `PUBLIC_BASE_URL` con HTTPS;
- PostgreSQL;
- `FIELD_ENCRYPTION_KEY`;
- SMTP desde el panel.

La carpeta `private_media` **no debe publicarse mediante Nginx ni Apache**. Las cédulas y fotografías solo deben entregarse a través de las vistas autenticadas del CRM.

## Estructura principal

```text
backend/apps/
├── accounts/        acceso y recuperación de contraseña
├── auditlog/        auditoría interna
├── clients/         clientes de apoyo para contratos
├── common/          utilidades, estilos y numeración
├── company/         empresa y SMTP
├── contracts/       módulo principal de contratos y firma
├── dashboard/       panel principal
├── installations/   módulo principal de instalaciones y técnicos
└── notifications/   envío y registro de correos
```

## Seguridad implementada

- CSRF de Django.
- Cookies de sesión seguras en producción.
- Protección contra intentos reiterados de acceso con django-axes.
- Contraseñas con Argon2/PBKDF2.
- Cabeceras CSP, X-Frame-Options y políticas de navegador.
- SMTP cifrado con clave externa.
- Documentos de identidad fuera del almacenamiento multimedia público.
- Enlace de firma basado en UUID aleatorio.
- Enlace invalidado al firmar o rechazar.
- Auditoría de creación, edición, envío y asignaciones.
- Hash de integridad del contrato firmado.

## Nota legal

El proyecto proporciona mecanismos técnicos para consentimiento y firma electrónica, pero los textos contractuales definitivos, políticas de privacidad, retención documental y requisitos regulatorios de telecomunicaciones deben ser revisados por la empresa y, cuando corresponda, por asesoría legal local antes de producción.
