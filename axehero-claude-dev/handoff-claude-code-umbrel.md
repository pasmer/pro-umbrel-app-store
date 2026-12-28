# Handoff tecnico --- Claude Code remoto su Umbrel

**Stato:** pacchetto di configurazione preparato; installazione e
collaudo sull'hardware non ancora eseguiti.\
**Data handoff:** 25 dicembre 2026\
**Destinazione:** Raspberry Pi 5 (8 GB RAM) con Umbrel e Tailscale\
**Client mobile:** Termius su iPhone\
**Ambiente remoto:** container Docker Debian ARM64 con SSH, Git, Claude
Code e Herdr TUI

------------------------------------------------------------------------

## 1. Obiettivo

Predisporre un ambiente di sviluppo sempre disponibile su Umbrel,
raggiungibile dall'iPhone tramite Tailscale e Termius. Claude Code deve
essere eseguito sul Raspberry Pi, non sull'iPhone e non deve dipendere
dal MacBook acceso.

L'utente sceglie e clona manualmente le repository GitHub da utilizzare:
non è previsto il download automatico di tutte le repository.

## 2. Decisioni architetturali

  -----------------------------------------------------------------------
  Area                                Decisione
  ----------------------------------- -----------------------------------
  Host                                Umbrel su Raspberry Pi 5, ARM64, 8
                                      GB RAM

  Isolamento                          Container Docker dedicato

  Sistema container                   Debian Bookworm slim, immagine
                                      Node.js 22

  Accesso                             SSH direttamente nel container

  Rete                                Porta TCP 2222 pubblicata
                                      esclusivamente sull'IPv4 Tailscale
                                      dell'host

  Client                              Termius su iPhone

  Autenticazione SSH                  Chiave pubblica Ed25519; password
                                      disabilitata

  Utente container                    `dev` (UID/GID 1000)

  Coding agent                        Claude Code

  Gestione sessioni                   Herdr TUI

  Versionamento                       Git, con chiave GitHub separata
                                      dalla chiave Termius

  Repository                          Clone manuale, selettivo

  Persistenza                         Bind mount sotto
                                      `/storage/claude-dev`
  -----------------------------------------------------------------------

### Schema logico

``` text
iPhone
└── Termius + chiave privata Ed25519
    └── Tailscale
        └── Umbrel / Raspberry Pi 5
            └── TCP 2222 (bind sull'IP Tailscale)
                └── Docker: claude-dev
                    ├── OpenSSH
                    ├── Git
                    ├── Claude Code
                    ├── Herdr TUI
                    └── /workspace
                        └── repository selezionate
```

Tailscale resta installato e gestito sull'host Umbrel. Non viene
installato un secondo client Tailscale nel container.

## 3. Pacchetto di installazione

Archivio di riferimento: `claude-dev-umbrel.zip`.

Contenuto:

``` text
claude-dev-umbrel/
├── Dockerfile
├── docker-compose.yml
├── entrypoint.sh
├── sshd_config
├── install.sh
├── .env.example
└── README.md
```

Ruolo dei file:

-   `Dockerfile`: immagine Debian/Node con OpenSSH, Git e strumenti di
    base.
-   `docker-compose.yml`: container, riavvio automatico, volumi
    persistenti e binding della porta SSH.
-   `entrypoint.sh`: inizializzazione dell'utente, delle host key SSH e
    installazione iniziale di Claude Code e Herdr.
-   `sshd_config`: accesso SSH consentito soltanto all'utente `dev`
    tramite chiave pubblica.
-   `install.sh`: controlli preliminari, rilevamento IP Tailscale,
    creazione directory e avvio Compose.
-   `.env.example`: esempio della variabile `TAILSCALE_IP`.
-   `README.md`: istruzioni operative incluse nel pacchetto.

Il pacchetto è stato ispezionato a livello di contenuto. Non è stato
eseguito un build Docker né un collaudo reale su Umbrel: la
compatibilità effettiva delle versioni degli installer remoti e i
permessi del filesystem devono essere verificati durante il deployment.

## 4. Persistenza e dati

Il progetto usa questa struttura persistente sull'host:

``` text
/storage/claude-dev/
├── home/
│   ├── .claude/
│   ├── .config/
│   ├── .local/
│   └── .ssh/
├── projects/
│   ├── repository-1/
│   └── repository-2/
└── ssh/
    ├── authorized_keys
    └── hostkeys/
        └── ssh_host_ed25519_key
```

  ----------------------------------------------------------------------------------------------------
  Percorso host                               Mount container                  Contenuto
  ------------------------------------------- -------------------------------- -----------------------
  `/storage/claude-dev/home`                  `/home/dev`                      Configurazione Claude,
                                                                               Herdr e chiavi GitHub

  `/storage/claude-dev/projects`              `/workspace`                     Repository selezionate

  `/storage/claude-dev/ssh/authorized_keys`   `/etc/ssh/authorized_keys/dev`   Chiave pubblica Termius

  `/storage/claude-dev/ssh/hostkeys`          `/var/lib/ssh`                   Identità SSH del server
  ----------------------------------------------------------------------------------------------------

La ricostruzione del container non dovrebbe cancellare questi dati. Un
riavvio del container o dell'host, tuttavia, interrompe i processi
attivi: la persistenza dei file e del layout di Herdr non equivale alla
persistenza dei processi in esecuzione.

**Attenzione:** la directory `/home/dev` contiene credenziali e dati
sensibili. Non va committata in Git né condivisa. Prevedere backup
protetti e verificare che siano effettivamente inclusi nel backup di
Umbrel.

## 5. Prerequisiti

Prima di installare verificare sull'host Umbrel:

``` bash
tailscale status
tailscale ip -4
docker --version
docker compose version
docker info --format '{{.Architecture}}'
```

Risultati attesi:

-   Umbrel connesso al tailnet.
-   Un IPv4 Tailscale nel range `100.x.x.x`.
-   Docker e Docker Compose funzionanti.
-   Architettura `aarch64` (o equivalente ARM64).

Verificare inoltre che `/storage` esista e sia scrivibile dall'utente
Umbrel oppure che sia possibile predisporre il percorso con i permessi
corretti. Non assumere che il percorso `/storage` sia presente in tutte
le installazioni Umbrel: se non esiste, scegliere un percorso
persistente realmente disponibile e aggiornare coerentemente
`install.sh` e `docker-compose.yml`.

Sul telefono:

1.  Installare/attivare Tailscale e verificare che sia nello stesso
    tailnet dell'Umbrel.
2.  In Termius generare una coppia di chiavi Ed25519.
3.  Copiare la sola chiave **pubblica** per la configurazione sul
    server.
4.  Conservare la chiave privata in Termius.

## 6. Installazione prevista

### 6.1 Trasferimento

Estrarre `claude-dev-umbrel.zip` e trasferire la cartella
`claude-dev-umbrel` sull'host Umbrel, ad esempio tramite SMB o SCP.

Accedere all'host con un account amministrativo non-root e spostarsi
nella cartella:

``` bash
cd /percorso/claude-dev-umbrel
```

### 6.2 Avvio dello script

Passare allo script la chiave pubblica generata in Termius:

``` bash
chmod +x install.sh
./install.sh 'ssh-ed25519 AAAAC3... termius-iphone'
```

Lo script, secondo l'implementazione attuale:

1.  rifiuta l'esecuzione come root;
2.  verifica la presenza di Docker, Docker Compose e CLI Tailscale;
3.  legge l'IPv4 Tailscale dell'host;
4.  crea `/storage/claude-dev` e le sottodirectory;
5.  salva la chiave pubblica Termius in `ssh/authorized_keys`;
6.  genera `.env` con `TAILSCALE_IP`;
7.  esegue `docker compose build --pull`;
8.  avvia il servizio con `docker compose up -d`.

### 6.3 Verifica iniziale

``` bash
docker compose ps
docker logs -f claude-dev
```

Il primo avvio scarica e installa Claude Code e Herdr nel volume
persistente `/home/dev`. Attendere il completamento degli installer
prima di effettuare il primo accesso.

### 6.4 Configurazione Termius

Creare un host con i seguenti parametri:

  -----------------------------------------------------------------------
  Campo                               Valore
  ----------------------------------- -----------------------------------
  Address                             IPv4 Tailscale dell'Umbrel

  Port                                `2222`

  Username                            `dev`

  Authentication                      Chiave privata corrispondente alla
                                      chiave pubblica caricata

  Password                            Non utilizzata
  -----------------------------------------------------------------------

La porta Docker è configurata come `${TAILSCALE_IP}:2222:2222`, quindi
non dovrebbe essere pubblicata sull'indirizzo LAN o su tutte le
interfacce. Non sostituire questa configurazione con
`0.0.0.0:2222:2222`.

Dopo l'installazione, controllare il binding effettivo:

``` bash
docker port claude-dev
docker compose ps
```

## 7. Primo accesso e utilizzo

Dopo essersi collegati da Termius:

``` bash
whoami
cd /workspace
claude --version
herdr
```

Da Herdr aprire una shell/pane nella directory del progetto e avviare:

``` bash
claude
```

Comandi principali:

``` bash
herdr       # avvia o riaggancia la sessione Herdr
claude      # avvia Claude Code nella directory corrente
git status  # controlla lo stato del repository
```

Per scollegarsi senza terminare le sessioni Herdr, utilizzare la
sequenza di detach indicata dalla versione installata e verificata di
Herdr. Il README del pacchetto indica `Ctrl+B`, poi `q`: verificarne il
comportamento al primo utilizzo e non usare un comando di stop del
server Herdr se si vuole mantenere la sessione.

La disconnessione SSH non dovrebbe interrompere i processi gestiti da
Herdr. Un reboot del container o del Raspberry interrompe invece i
processi attivi.

## 8. Configurazione GitHub e repository selezionate

La chiave SSH di Termius serve soltanto per entrare nel container.
Generare una seconda chiave, dedicata a GitHub, dall'interno del
container come utente `dev`:

``` bash
ssh-keygen -t ed25519 \
  -C 'umbrel-claude-dev' \
  -f ~/.ssh/github_ed25519
```

Visualizzare e registrare su GitHub la chiave pubblica:

``` bash
cat ~/.ssh/github_ed25519.pub
```

Aggiungere la chiave come SSH key dell'account o come Deploy Key delle
sole repository necessarie, assegnando i permessi minimi richiesti.

Creare `~/.ssh/config`:

``` sshconfig
Host github.com
  HostName github.com
  User git
  IdentityFile ~/.ssh/github_ed25519
  IdentitiesOnly yes
```

Impostare i permessi e verificare:

``` bash
chmod 700 ~/.ssh
chmod 600 ~/.ssh/config ~/.ssh/github_ed25519
ssh -T git@github.com
```

Clonare esclusivamente i progetti necessari:

``` bash
cd /workspace
git clone git@github.com:OWNER/REPOSITORY.git
```

Repository già citate come possibili esempi, da clonare soltanto se
desiderato:

``` bash
git clone git@github.com:pasmer/operational-risk-management.git
git clone git@github.com:pasmer/ai-os.git
git clone git@github.com:pasmer/tmp-RAG.git
```

MacBook e Umbrel avranno copie di lavoro e sessioni Claude Code
indipendenti. GitHub è il punto di sincronizzazione. Prima di cambiare
ambiente, effettuare commit/push e pull nell'altro ambiente; evitare
modifiche concorrenti sullo stesso branch.

## 9. Autenticazione Claude Code

Claude Code deve essere autenticato separatamente nel nuovo ambiente.
Non presumere che le credenziali presenti sul Mac siano disponibili nel
container.

Al primo avvio:

``` bash
claude
```

Seguire il flusso di autenticazione mostrato da Claude Code. Se viene
fornito un URL, aprirlo nel browser dell'iPhone e completare il login;
inserire nel terminale l'eventuale codice richiesto.

Non inserire token o credenziali in file di progetto, repository Git o
messaggi condivisi. La directory `/home/dev` è persistente e contiene
dati sensibili.

## 10. Sicurezza

-   Mantenere Tailscale attivo e limitare l'accesso al servizio ai
    dispositivi/utenti autorizzati nel tailnet.
-   Mantenere il binding della porta SSH sull'IPv4 Tailscale; non
    pubblicare la porta su `0.0.0.0`.
-   Usare esclusivamente chiavi SSH; password login e root login sono
    disabilitati nella configurazione prevista.
-   Proteggere separatamente la chiave privata Termius e la chiave
    privata GitHub.
-   Assegnare alle chiavi GitHub solo i permessi necessari.
-   Non committare `.claude`, `.ssh`, file `.env`, token o contenuti di
    `/home/dev`.
-   Considerare Claude Code un agente con capacità di eseguire comandi e
    modificare i file del workspace. Usarlo solo su repository fidate e
    revisionare le modifiche prima del push.
-   Il container condivide il kernel dell'host: è isolamento
    applicativo, non una macchina virtuale o una barriera di sicurezza
    assoluta.
-   Prima di esporre il servizio, verificare ACL e policy del tailnet
    Tailscale.

## 11. Gestione e manutenzione

Comandi da eseguire sull'host, nella directory contenente
`docker-compose.yml`:

``` bash
docker compose ps
docker logs -f claude-dev
docker compose restart
docker compose down
docker compose up -d --build
```

`docker compose down` rimuove il container e la rete Compose, ma non i
bind mount persistenti sotto `/storage/claude-dev`.

Dentro il container:

``` bash
herdr
herdr update
claude
git status
```

Prima di aggiornare, fare un backup dei dati persistenti. Dopo un
aggiornamento di Claude Code o Herdr, verificare login, accesso alle
repository e riaggancio delle sessioni.

## 12. Troubleshooting

  --------------------------------------------------------------------------------------
  Problema                                  Controlli / rimedio
  ----------------------------------------- --------------------------------------------
  `bind: cannot assign requested address`   Verificare `tailscale ip -4`; aggiornare
                                            `TAILSCALE_IP` in `.env`; ricreare il
                                            servizio.

  Termius non si connette                   Verificare che iPhone e Umbrel siano online
                                            nello stesso tailnet, porta `2222`, utente
                                            `dev` e binding Docker.

  `Permission denied (publickey)`           Confrontare la chiave pubblica Termius con
                                            `/storage/claude-dev/ssh/authorized_keys`;
                                            verificare che sia integra e senza
                                            interruzioni di riga.

  Installazione iniziale non terminata      Controllare `docker logs -f claude-dev` e
                                            connettività Internet dell'host/container.

  GitHub rifiuta la chiave                  Verificare che la chiave GitHub (non quella
                                            Termius) sia registrata e che
                                            `~/.ssh/config` punti al file corretto.

  Repository non scrivibile                 Verificare ownership e permessi di
                                            `/storage/claude-dev/projects` e del mount
                                            `/workspace`.

  Tailscale IP cambiato                     Aggiornare `TAILSCALE_IP` in `.env` e
                                            ricreare il container.
  --------------------------------------------------------------------------------------

## 13. Collaudo e criteri di accettazione

Il deployment può considerarsi completato quando tutti i seguenti test
sono superati:

-   [ ] `tailscale status` mostra Umbrel connesso.
-   [ ] Docker Compose è disponibile e l'architettura è ARM64.
-   [ ] Il container `claude-dev` è in esecuzione.
-   [ ] `docker port claude-dev` mostra il binding sull'IP Tailscale,
    porta `2222`.
-   [ ] Termius si collega usando la chiave privata corretta.
-   [ ] L'accesso avviene come utente `dev`, senza password.
-   [ ] `claude --version` restituisce una versione.
-   [ ] `herdr` si avvia e consente di creare/riagganciare una sessione.
-   [ ] Claude Code completa l'autenticazione.
-   [ ] Una repository selezionata viene clonata e modificata
    correttamente.
-   [ ] Un push GitHub funziona con la chiave dedicata.
-   [ ] La disconnessione e riconnessione di Termius non interrompono la
    sessione Herdr.
-   [ ] Un riavvio del container conserva repository, configurazione e
    dati persistenti.
-   [ ] Un backup dei dati persistenti è stato configurato e verificato.

## 14. Rischi e punti ancora da verificare

1.  **Percorso `/storage`:** verificare che esista e sia persistente
    nella specifica installazione Umbrel. Se non lo è, adeguare i
    percorsi nel pacchetto.
2.  **Installer remoti:** gli script installano Claude Code e Herdr
    scaricando contenuti da Internet al primo avvio. Verificare URL,
    release e compatibilità ARM64 al momento dell'installazione.
3.  **Permessi bind mount:** controllare ownership e scrittura delle
    directory montate, soprattutto `/workspace` e `/home/dev`.
4.  **Risorse:** Raspberry Pi 5 con 8 GB condivide RAM e CPU con gli
    altri servizi Umbrel. Iniziare con un singolo agente e monitorare
    memoria, swap, temperatura e carico.
5.  **Sessioni dopo reboot:** Herdr può conservare layout e riferimenti
    alle sessioni, ma non mantiene vivi processi terminati dal reboot.
6.  **Hardening:** la porta è vincolata all'indirizzo Tailscale, ma le
    ACL del tailnet devono essere verificate. Il container non è una VM.
7.  **Backup:** proteggere il volume home, che contiene autenticazioni e
    chiavi, oltre alle repository.

## 15. Prossime attività

Ordine consigliato:

1.  Verificare prerequisiti host e percorso persistente.
2.  Trasferire ed estrarre il pacchetto.
3.  Generare la chiave Ed25519 in Termius.
4.  Eseguire `install.sh`.
5.  Verificare build, log e binding Tailscale.
6.  Collegarsi da iPhone.
7.  Autenticare Claude Code.
8.  Configurare la chiave GitHub dedicata.
9.  Clonare una sola repository pilota.
10. Testare detach/reattach Herdr, riavvio e backup.
11. Solo dopo il collaudo, aggiungere le altre repository selezionate.

------------------------------------------------------------------------

**Stato finale del handoff:** progetto e configurazioni iniziali
documentati. Il deployment sul Raspberry Pi e i test di accettazione
sono ancora da eseguire; non considerare l'ambiente operativo finché i
test della sezione 13 non sono completati.
