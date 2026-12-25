# Interfaz gráfica — Windows y Linux

[Índice de guías](../../README.ES.md) · [English](../en/gui.md) · [Português (Brasil)](../pt-br/gui.md) · [Español](../es/gui.md)

La GUI es la opción predeterminada para Windows y Linux nativos. La misma ventana Python controla ambos sistemas; los iniciadores de terminal siguen en [Otras formas de ejecutar](terminal.md). El contenedor no utiliza la GUI.


Windows también ofrece el modo experimental **Another device on the LAN** con Npcap + WinDivert; sigue la [guía LAN en Windows](windows-lan.md). Los modos LAN en Linux y Ethernet local conservan su configuración.

Usa **Patch game** para preparar tu ISO original de EE. UU. antes de jugar. La pestaña reconoce los dos juegos compatibles por SHA-256 y verifica la copia parcheada sin necesitar xdelta3. Consulta las revisiones y los hashes en los [requisitos del parche](prerequisites.md#2-aplica-el-parche-a-la-imagen-del-juego).

## 1. Instala los requisitos

Completa los [requisitos de parche del juego y cuenta](prerequisites.md).

- **Windows:** instala Python desde su sitio oficial, [Npcap](https://npcap.com/#download) por separado y [OpenVPN Community](https://openvpn.net/community/) con **Install Now**. OpenVPN Connect es otro producto.
- **Linux:**

En Linux, concede permiso de **ejecución** al iniciador una vez con `chmod +x start-gui.sh`. Después, ábrelo desde el gestor de archivos y elige **Ejecutar** o **Ejecutar en terminal**, si está disponible. Algunos gestores requieren habilitar los scripts ejecutables en las preferencias. El comando de terminal de abajo sigue disponible. instala Tkinter y un agente de autorización del escritorio, además de las dependencias del modo del bridge. En Debian/Ubuntu:

```sh
sudo apt install python3-venv python3-tk iproute2 nftables procps policykit-1
```

## 2. Abre la aplicación

Ejecuta desde la carpeta de la aplicación como usuario normal. La configuración de red solicita autorización de administrador por separado.

**Windows:**

Haz doble clic en **start-gui.bat** en la carpeta de la aplicación como usuario normal. Abre PowerShell con `-ExecutionPolicy Bypass` solo para ese proceso. También puedes iniciarlo manualmente desde PowerShell:

```powershell
.\start-gui.ps1
```

Si la directiva de ejecución bloquea el iniciador, usa:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\start-gui.ps1
```

**Linux:**

En Linux, concede permiso de **ejecución** al iniciador una vez con `chmod +x start-gui.sh`. Después, ábrelo desde el gestor de archivos y elige **Ejecutar** o **Ejecutar en terminal**, si está disponible. Algunos gestores requieren habilitar los scripts ejecutables en las preferencias. El comando de terminal de abajo sigue disponible.

```sh
chmod +x start-gui.sh
./start-gui.sh
```

Los iniciadores preparan `.venv` e instalan las bibliotecas Python automáticamente. En **Setup**, comprueba las dependencias y abre las páginas oficiales de descarga.

### Errores de permisos después de ejecutar como administrador

Ejecuta la GUI como **usuario normal tanto en Windows como en Linux**: no uses Ejecutar como Administrador para la GUI en Windows ni sudo para la GUI en Linux. Acepta la elevación solo para el auxiliar de red al pulsar **Start bridge**.

Los archivos de cuenta o carpetas de tarjetas creados antes como Administrador/root o por otro usuario pueden provocar **PermissionError** al ejecutar la GUI como usuario normal. Usa **Open credentials folder** para localizar los archivos de cuenta. Conserva el código REO1 y los archivos guardados, y corrige el acceso únicamente a la carpeta/archivo de esta aplicación para tu usuario actual. No borres todo el directorio `.local` ni cambies los permisos de carpetas no relacionadas. Consulta también la [configuración nativa de Windows](windows.md).

## 3. Prepara la cuenta (opcional)

La preparación de la cuenta es independiente del reenvío de paquetes. Puedes pulsar **Start bridge** directamente sin abrir esta pestaña ni cargar credenciales guardadas. Usa estas herramientas opcionales solo para crear/importar una cuenta, consultar sus datos de acceso o generar memory cards. El juego sigue necesitando su propia cuenta válida y el guardado correspondiente.

En **Account & memory cards**, selecciona una cuenta guardada, crea un usuario nuevo o pega un código REO1 existente. Pulsa **Prepare account**. El código permanece visible al pegarlo.

Si falla la importación de un código REO1, cierra el aviso y pulsa **Copy diagnostic report** antes de salir de la aplicación. **Recent account attempts** muestra hasta cinco intentos de la sesión, con la hora, la etapa, el resultado y los códigos HTTP o de error disponibles. Estas entradas omiten el usuario, la contraseña, el código REO1, las rutas y el texto original del error. Comparte el informe y mantén en privado los datos de la pestaña de cuenta.

Para cada conexión HTTPS o WSS con Outbreak Web, el Bridge crea un nuevo contexto TLS y verifica el dominio, las fechas de validez y la cadena de certificados que presenta el servidor. Utiliza las autoridades públicas de **certifi**, cuya versión aparece en el informe. Los iniciadores nativos buscan actualizaciones de esta lista al arrancar. La conexión puede fallar en redes que exijan una autoridad privada para inspeccionar el tráfico.

Tras un error de certificado o TLS en HTTPS o WSS, la GUI consulta automáticamente los certificados que presenta el servidor mediante una conexión directa independiente. Pulsa **Copy diagnostic report** una vez y espera a que el botón vuelva a estar disponible. El informe incluye la hora local y la diferencia con UTC, el emisor, las fechas de validez y la huella SHA-256 de cada certificado disponible. En Python 3.10 a 3.12 solo aparece el certificado del servidor. La consulta no envía datos de la cuenta ni del juego. El resultado puede diferir de la conexión original, especialmente si hay un proxy. El Bridge sigue verificando los certificados al preparar la cuenta y al abrir el túnel.

Las cuentas nuevas generan las dos tarjetas automáticamente. Al importar, marca **Generate memory cards when importing this account** solo si lo necesitas. El progreso existente se conserva según las [reglas de la cuenta](prerequisites.md). La ventana muestra usuario, contraseña del juego, código REO1 y rutas de las tarjetas, con botones para copiar. Mantén estos datos privados.

Con **Saved account** seleccionado, pulsa **Create memory cards** para generar las tarjetas de esa cuenta sin importarla otra vez. Funciona sin conexión y conserva las tarjetas y el progreso existentes. **Open memory-card folder** abre el gestor de archivos del sistema. **Open credentials folder** abre la carpeta del archivo de cuentas guardadas (`identities.json`).

## 4. Conecta

En **Connection**, elige:

- **PCSX2 on this computer:** disponible en Windows y Linux. Consulta [Windows](windows.md) o [Linux](linux.md) para configurar el emulador: **PCAP Switched**, `obw-pcsx2`, interceptación DHCP desactivada, DNS automático y un perfil automático nuevo dentro del juego.
- **Another device on the LAN:** el host Linux está validado; el host Windows experimental usa la [guía LAN en Windows](windows-lan.md). Selecciona la interfaz conectada a los clientes; la ventana muestra la IP del gateway/DNS tras iniciar. Configura [Android](android.md), [PS2 real](ps2.md) u otro cliente LAN según la [guía del gateway](lan.md).

En Windows, el nombre de una TAP dedicada existente es opcional. Si no se encuentra `tapctl.exe`, una ventana permite localizar el archivo.

Pulsa **Start bridge** y acepta la solicitud del sistema. Espera **Ready** antes de conectar el juego. Usa tu tarjeta correspondiente y tu contraseña del juego; mostrarlas en la pestaña de cuenta es opcional.

## 5. Cierra y diagnostica

**Stop** y cerrar la ventana solicitan la misma limpieza de red. La ventana espera a que termine el auxiliar; no fuerces el cierre durante la limpieza. No hay apagado por duración o inactividad.

El estado de conexión y los contadores aparecen en el área de actividad. **Copy diagnostic report** copia información de la plataforma y mensajes de actividad, excluyendo los campos de la cuenta.

Durante Stop, el registro distingue el envío del comando, la confirmación del auxiliar de red, la cancelación del controlador y la eliminación del adaptador. Si sigue bloqueado, usa **Copy diagnostic report** cuando aparezcan los mensajes de espera. Incluye el PID del auxiliar, identificadores del código, etapa actual, tiempo desde las señales de actividad y funciones de la aplicación, sin contenido de paquetes, datos de cuenta ni variables locales.

El informe también identifica el receptor de comandos y qué señal de Stop reconoció el auxiliar. Windows dispone de una señal nativa adicional por ejecución, independiente del canal TCP de control; ambas solicitan la misma limpieza.
