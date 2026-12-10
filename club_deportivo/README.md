Xixi FC: aplicación Django con CRUD de jugadores, API JWT, Swagger y MariaDB.
No usa SQLite. Consulta ..\README_COMPARTIR.txt para instalación.

Login: usuario de hasta 35 caracteres; clave de al menos 8 caracteres, una
mayúscula, dos números y un carácter especial. Bloqueo tras 3 intentos
fallidos. La cookie sobrevive al cierre del navegador y la sesión vence tras
15 minutos sin actividad. La cookie persiste al cerrar el navegador; el
servidor vuelve a pedir login al superar esos 15 minutos sin actividad. API:
/api/login/, /api/refresh/, /api/logout/, /api/jugadores/. Swagger:
/api/docs/ y /api/schema.json. En Swagger, inicia sesión y usa Authorize con
`Bearer <access>` para probar las operaciones protegidas.
La clave local .secret-key se genera al iniciar y no se distribuye.
En VS Code, ejecuta la configuración “Django: Xixi FC” con F5. Usa MariaDB
local en 127.0.0.1:3307 y el sitio en http://127.0.0.1:8001/. Postman está en
..\postman; selecciona el entorno “Xixi FC - Local” y configura allí las
credenciales locales.
