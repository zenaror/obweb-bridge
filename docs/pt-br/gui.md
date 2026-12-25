# Interface gráfica — Windows e Linux

[Índice dos guias](../../README.PTBR.md) · [English](../en/gui.md) · [Português (Brasil)](../pt-br/gui.md) · [Español](../es/gui.md)

A GUI é o padrão para execução nativa no Windows e no Linux. A mesma janela Python controla os dois sistemas; os inicializadores de terminal continuam em [Outras formas de executar](terminal.md). O container não usa a GUI.


O Windows também oferece o modo experimental **Another device on the LAN** com Npcap + WinDivert; siga o [guia de LAN no Windows](windows-lan.md). Os modos LAN no Linux e Ethernet local mantêm a configuração existente.

Use **Patch game** para preparar sua ISO original dos EUA antes de jogar. A guia reconhece os dois jogos suportados pelo SHA-256 e verifica a cópia com patch sem exigir xdelta3. Veja as revisões e os hashes nos [pré-requisitos do patch](prerequisites.md#2-aplique-o-patch-à-imagem-do-jogo).

## 1. Instale os pré-requisitos

Conclua os [pré-requisitos de patch do jogo e conta](prerequisites.md).

- **Windows:** instale Python pelo site oficial, [Npcap](https://npcap.com/#download) separadamente e [OpenVPN Community](https://openvpn.net/community/) usando **Install Now**. OpenVPN Connect é outro produto.
- **Linux:**

No Linux, dê permissão de **execução** ao inicializador uma vez com `chmod +x start-gui.sh`. Depois, abra pelo gerenciador de arquivos e escolha **Executar** ou **Executar no terminal**, se disponível. Alguns gerenciadores exigem habilitar scripts executáveis nas preferências. O comando pelo terminal abaixo continua disponível. instale Tkinter e um agente de autorização do desktop, além das dependências do modo da ponte. No Debian/Ubuntu:

```sh
sudo apt install python3-venv python3-tk iproute2 nftables procps policykit-1
```

## 2. Abra o aplicativo

Execute na pasta do aplicativo como usuário comum. A configuração de rede pede autorização de administrador separadamente.

**Windows:**

Dê dois cliques em **start-gui.bat** na pasta do aplicativo como usuário comum. Ele abre o PowerShell com `-ExecutionPolicy Bypass` somente para esse processo. Você também pode iniciar manualmente pelo PowerShell:

```powershell
.\start-gui.ps1
```

Se a política de execução bloquear o inicializador, use:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\start-gui.ps1
```

**Linux:**

No Linux, dê permissão de **execução** ao inicializador uma vez com `chmod +x start-gui.sh`. Depois, abra pelo gerenciador de arquivos e escolha **Executar** ou **Executar no terminal**, se disponível. Alguns gerenciadores exigem habilitar scripts executáveis nas preferências. O comando pelo terminal abaixo continua disponível.

```sh
chmod +x start-gui.sh
./start-gui.sh
```

Os inicializadores preparam a `.venv` e instalam as bibliotecas Python automaticamente. Em **Setup**, confira as dependências e abra as páginas oficiais de download.

### Erros de permissão após execuções como administrador

Execute a GUI como **usuário comum tanto no Windows quanto no Linux**: não use Executar como Administrador para a GUI no Windows nem sudo para a GUI no Linux. Aprove a elevação apenas do auxiliar de rede ao clicar em **Start bridge**.

Arquivos de conta ou pastas de memory cards criados antes como Administrador/root ou por outro usuário podem causar **PermissionError** quando a GUI passa a rodar como usuário comum. Use **Open credentials folder** para localizar os arquivos de conta. Preserve o REO1 e os arquivos salvos e corrija o acesso somente à pasta/arquivo desse aplicativo para o seu usuário atual. Não apague a pasta `.local` inteira nem altere permissões de pastas não relacionadas. Consulte também o [setup nativo no Windows](windows.md).

## 3. Prepare a conta (opcional)

A preparação da conta é independente do encaminhamento de pacotes. Você pode clicar em **Start bridge** diretamente, sem abrir essa aba nem carregar credenciais salvas. Use essas ferramentas opcionais apenas para criar/importar conta, consultar os dados de login ou gerar memory cards. O jogo continua exigindo sua própria conta válida e o save correspondente.

Em **Account & memory cards**, selecione uma conta salva, crie um novo usuário ou cole um código REO1 existente. Clique em **Prepare account**. O código fica visível ao colar.

Se a importação do REO1 falhar, feche o aviso e use **Copy diagnostic report** antes de sair do aplicativo. A seção **Recent account attempts** mostra até cinco tentativas da sessão, com horário, etapa, resultado e códigos HTTP ou de erro disponíveis. Esses registros omitem usuário, senha, código REO1, caminhos e o texto original do erro. Compartilhe o relatório e mantenha os dados da aba de conta em sigilo.

A cada conexão HTTPS ou WSS com o Outbreak Web, o Bridge cria um novo contexto TLS e verifica o domínio, a validade e a cadeia enviada pelo servidor. Usa as autoridades públicas do **certifi**, cuja versão aparece no relatório. Os inicializadores nativos consultam atualizações dessa lista ao abrir o aplicativo. Se a rede exigir uma autoridade privada para inspecionar o tráfego, a conexão pode falhar.

Após um erro de certificado ou TLS em HTTPS ou WSS, a GUI consulta automaticamente os certificados apresentados pelo servidor em uma conexão direta separada. Clique uma vez em **Copy diagnostic report** e espere o botão voltar a ficar disponível. O relatório inclui o horário local e o deslocamento em relação ao UTC, o emissor, as datas de validade e a impressão digital SHA-256 de cada certificado disponível. No Python 3.10 a 3.12, só aparece o certificado do servidor. A consulta não envia dados da conta ou do jogo. O resultado pode diferir da conexão original, especialmente com proxy. O Bridge continua verificando os certificados na preparação da conta e no túnel.

Contas novas geram os dois cartões automaticamente. Ao importar, marque **Generate memory cards when importing this account** somente se precisar. O progresso existente é preservado conforme as [regras da conta](prerequisites.md). A janela exibe usuário, senha do jogo, código REO1 e caminhos dos cartões, com botões de cópia. Mantenha esses dados privados.

Com **Saved account** selecionado, clique em **Create memory cards** para gerar os cartões dessa conta sem importá-la novamente. Isso funciona offline e preserva cartões e progresso existentes. **Open memory-card folder** abre o gerenciador de arquivos do sistema. **Open credentials folder** abre a pasta do arquivo de contas salvas (`identities.json`).

## 4. Conecte

Em **Connection**, escolha:

- **PCSX2 on this computer:** disponível no Windows e no Linux. Consulte [Windows](windows.md) ou [Linux](linux.md) para configurar o emulador: **PCAP Switched**, `obw-pcsx2`, interceptação DHCP desligada, DNS automático e novo perfil automático dentro do jogo.
- **Another device on the LAN:** o host Linux está validado; o host Windows experimental usa o [guia de LAN no Windows](windows-lan.md). Selecione a interface conectada aos clientes; a janela mostra o IP do gateway/DNS após iniciar. Configure o [Android](android.md), [PS2 real](ps2.md) ou outro cliente pela LAN conforme o [guia do gateway](lan.md).

No Windows, o nome de uma TAP dedicada existente é opcional. Se o `tapctl.exe` não for encontrado, uma janela permite localizar o arquivo.

Clique em **Start bridge** e aprove a solicitação do sistema. Aguarde **Ready** antes de conectar o jogo. Use seu memory card correspondente e sua senha do jogo; exibi-los na aba da conta é opcional.

## 5. Encerre e diagnostique

**Stop** e o fechamento da janela solicitam a mesma limpeza de rede. A janela aguarda o auxiliar encerrar; não force o fechamento durante a limpeza. Não há desligamento por duração ou inatividade.

O estado da conexão e os contadores aparecem na área de atividade. **Copy diagnostic report** copia informações da plataforma e mensagens de atividade, excluindo os campos da conta.

Durante o Stop, o log distingue envio do comando, confirmação pelo auxiliar de rede, cancelamento no driver e remoção do adaptador. Se continuar parado, use **Copy diagnostic report** após aparecerem as mensagens de espera. O relatório inclui PID do auxiliar, identificadores do código, etapa atual, tempo desde os sinais de atividade e funções do aplicativo em execução, sem conteúdo de pacotes, dados da conta ou variáveis locais.

O relatório também identifica o receptor de comandos e qual sinal de Stop foi reconhecido pelo auxiliar. No Windows há um sinal nativo adicional por execução, independente do canal TCP de controle; ambos solicitam a mesma limpeza.
