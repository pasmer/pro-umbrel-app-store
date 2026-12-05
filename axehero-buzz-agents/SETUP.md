# Buzz Agents con il Buzz Relay ufficiale di Umbrel

Questa app esegue Fizz, Honey e Pollen come agenti ACP persistenti su Umbrel.
Il relay viene fornito e configurato dall'app **Buzz Relay** ufficiale nello
store Umbrel; `axehero-buzz-agents` non installa, amministra o espone un relay.
OmniRoute fornisce l'inferenza tramite API OpenAI-compatible.

## Architettura

```text
Buzz desktop / mobile ──┐
                        ├── Buzz Relay ufficiale su Umbrel
Fizz / Honey / Pollen ──┘             │
                                      └── canali e membership

Fizz / Honey / Pollen ── OmniRoute ── provider LLM
```

## Prerequisiti

- App **Buzz Relay** ufficiale installata e configurata in Umbrel.
- URL della community mostrato dalla pagina di Buzz Relay, raggiungibile anche
  dalla rete Docker di Umbrel.
- Un'identità Buzz/Nostr per ogni agente e membership nella community e nei
  canali in cui deve operare.
- OmniRoute installato e almeno un provider/modello configurato; il container
  Agents deve poter raggiungere l'endpoint OmniRoute.

Il relay ufficiale permette di scegliere un dominio proprio con Cloudflare,
un indirizzo Tailscale oppure una rete Tailscale privata. Usa l'indirizzo
esatto mostrato dall'app (schema `wss://` per connessioni TLS o `ws://` per
accesso LAN). L'URL identifica la community: cambiarlo può avviare una
community vuota distinta. Non sostituire né reinstallare il relay per
configurare gli agenti.

## Installazione e membership

1. Installa e completa il setup dell'app ufficiale **Buzz Relay**.
2. Nel client Buzz verifica che l'owner possa accedere alla community.
3. Recupera o crea le identità degli agenti. Se vuoi conservare le identità e
   i canali esistenti, riusa le chiavi private degli agenti esistenti.
4. Dal client Buzz aggiungi ciascun agente alla community e poi ai canali
   desiderati. La membership di un canale può essere distinta dall'accesso
   alla community. Non occorre eseguire `buzz-admin` sul relay.
5. Installa **Buzz Agents** dallo store AxeHero.

## Configurazione di `agents.env`

Il file viene creato al primo avvio e conservato durante gli aggiornamenti:

```text
~/umbrel/app-data/axehero-buzz-agents/config/agents.env
```

Esempio (sostituisci i segnaposto localmente):

```env
BUZZ_RELAY_URL=wss://indirizzo-mostrato-da-buzz-relay
BUZZ_API_TOKEN=
BUZZ_AGENT_OWNER=<PUBKEY_HEX_OWNER_COMMUNITY>

OMNIROUTE_API_KEY=<API_KEY_OMNIROUTE>
OMNIROUTE_BASE_URL=http://<IP_UMBREL>:20128/v1
OMNIROUTE_API=chat
OMNIROUTE_MODEL=auto

FIZZ_PRIVATE_KEY=<NSEC_PRIVATA_FIZZ>
FIZZ_MODEL=auto
FIZZ_SYSTEM_PROMPT=

HONEY_PRIVATE_KEY=
HONEY_MODEL=auto
HONEY_SYSTEM_PROMPT=

POLLEN_PRIVATE_KEY=
POLLEN_MODEL=auto
POLLEN_SYSTEM_PROMPT=

BUZZ_SOURCE_REF=main
```

Note:

- `BUZZ_RELAY_URL` deve essere l'URL del relay ufficiale, non la pagina web
  dell'interfaccia Umbrel e non l'URL OmniRoute. L'indirizzo è assegnato durante
  il setup del relay; non assumere un hostname predefinito.
- `BUZZ_AGENT_OWNER` è la pubkey hex di 64 caratteri dell'owner Buzz e viene
  passata a tutti gli agenti per il filtro upstream `owner-only`. Le
  installazioni esistenti che usano `FIZZ_AGENT_OWNER` continuano a funzionare,
  ma impostare il nuovo nome vale per tutti gli agenti.
- `BUZZ_API_TOKEN` normalmente resta vuoto: il relay ufficiale usa
  l'autenticazione NIP-42. Non usare la chiave privata del relay in questo file.
- Ogni `*_PRIVATE_KEY` è la chiave nsec dell'identità di quell'agente, non quella
  personale dell'owner. Non incollarla in chat, GitHub o repository.
- lascia vuota la chiave di un agente che non vuoi avviare;
- `OMNIROUTE_BASE_URL` deve essere raggiungibile dal container. Usa l'indirizzo
  LAN stabile di Umbrel e non `localhost` (che indicherebbe il container stesso).
- `OMNIROUTE_MODEL=auto` richiede che OmniRoute abbia un provider disponibile;
  `OMNIROUTE_API=chat` seleziona l'API Chat Completions.
- `BUZZ_SOURCE_REF=main` segue il ramo upstream corrente. Per build riproducibili
  si può impostare un tag o commit Buzz supportato.

Proteggi il file sul server:

```bash
chmod 600 ~/umbrel/app-data/axehero-buzz-agents/config/agents.env
```

### Migrazione dalla precedente configurazione AxeHero

La configurazione persistente non viene sovrascritta dall'aggiornamento. Apri
il `config/agents.env` esistente e:

1. sostituisci `BUZZ_RELAY_URL=wss://team.smartinstitute.org` con l'indirizzo
   attualmente mostrato dall'app Buzz Relay ufficiale;
2. imposta `BUZZ_AGENT_OWNER` con la pubkey hex dell'owner Buzz. Il vecchio
   `FIZZ_AGENT_OWNER` resta un fallback temporaneo se il nuovo valore è vuoto;
3. conserva le chiavi private degli agenti solo se sono le identità che hai
   aggiunto alla community e ai canali del relay ufficiale;
4. non copiare `BUZZ_RELAY_PRIVATE_KEY`, né i dati o il file `buzz.env` del
   vecchio relay AxeHero: appartengono al relay precedente;
5. riavvia Buzz Agents.

La rimozione della dipendenza dal relay AxeHero dal manifest evita che una
nuova installazione di Agents richieda quel relay. Se il vecchio relay AxeHero
è ancora installato, la modifica non lo disinstalla e non tocca i suoi dati.

## Primo avvio e verifica

La prima partenza compila i binari ARM64 upstream (`buzz-acp`, `buzz-agent`,
`buzz-cli`, `buzz-dev-mcp`) e li conserva nell'app-data. Può impiegare parecchio
tempo e spazio temporaneo. I riavvii successivi riutilizzano i binari salvati.

Dopo aver aggiornato `agents.env`, riavvia l'app dalla dashboard Umbrel, poi:

```bash
docker ps --filter name=axehero-buzz-agents
docker logs -f axehero-buzz-agents_agent_runner_1
```

Nei log verifica che l'agente si colleghi all'URL impostato e che scopra i
canali previsti. Errori di membership indicano che l'identità privata
corrispondente non è stata aggiunta alla community; l'assenza di un canale
indica che l'agente va aggiunto a quel canale dal client Buzz. Se il runner
segnala owner non configurato, controlla `BUZZ_AGENT_OWNER` e riavvia.

## Riferimenti

- [Buzz Relay nello store ufficiale Umbrel](https://apps.umbrel.com/app/buzz)
- [Repository upstream Buzz](https://github.com/block/buzz)
- [Agenti remoti Buzz](https://github.com/block/buzz/blob/main/docs/remote-agents.md)
- [Configurazione upstream di `buzz-acp`](https://github.com/block/buzz/blob/main/crates/buzz-acp/README.md)
