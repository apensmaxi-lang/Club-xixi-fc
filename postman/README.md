XIXI FC - POSTMAN

1. Ejecuta iniciar.bat en VS Code y confirma que Django esté disponible en
   http://127.0.0.1:8001/ (Swagger: /api/docs/).
2. Abre Postman con abrir_postman.bat.
3. Importa Xixi_FC_EVA04.postman_collection.json y
   Xixi_FC_Local.postman_environment.json.
4. Selecciona el entorno “Xixi FC - Local”. En sus variables, completa
   username y password con una cuenta local. El password es secreto y queda
   guardado solo en Postman; los archivos no incluyen credenciales.
5. Ejecuta las solicitudes de “Autenticación JWT” en orden y luego
   “Jugadores CRUD”. Login/Refresh guardan los tokens automáticamente;
   Crear jugador guarda jugadorId; Logout revoca los tokens.

baseUrl ya apunta a http://127.0.0.1:8001. Si cambias el puerto, actualízalo
en el entorno. La colección incluye casos de éxito y respuestas esperadas
400/401/404. La corrida anterior del Postman CLI está en
resultado_postman_cli.txt.
