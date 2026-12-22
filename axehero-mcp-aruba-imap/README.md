# MCP Aruba IMAP per Umbrel

Server MCP in sola lettura che permette a Muse di cercare e leggere le email
di una casella Aruba. La password della casella resta sul Raspberry Pi.

```
Muse (VM nel cloud di Meta, nodo della tua tailnet)
  │  HTTPS + chiave API, dentro Tailscale
  ▼
Tailscale Serve sull'Umbrel   https://NOME.TAILNET.ts.net:8443
  ▼
questa app                    127.0.0.1:8792
  │  IMAP con TLS verificato
  ▼
imaps.aruba.it:993
```

Muse non gira sull'iPhone: l'app mostra la chat, le richieste partono dal cloud
di Meta. Per questo Muse entra nella tailnet come dispositivo a sé, e Tailscale
sull'iPhone non serve a farlo funzionare.

Strumenti MCP: `list_folders`, `search_messages`, `read_message`,
`get_attachment`. Nessun invio, nessuna modifica, nessuna cancellazione.

## 1. Installa e inserisci le credenziali

Installa l'app dallo store AxeHero, poi apri il terminale di umbrelOS
(Impostazioni → Impostazioni avanzate → Terminale) oppure entra in SSH:

```bash
nano ~/umbrel/app-data/axehero-mcp-aruba-imap/data/imap.env
```

Scrivi queste due righe, senza virgolette e senza spazi attorno a `=`:

```
IMAP_USER=nome@tuodominio.it
IMAP_PASSWORD=la-tua-password
```

Salva e limita i permessi:

```bash
chmod 600 ~/umbrel/app-data/axehero-mcp-aruba-imap/data/imap.env
```

Apri l'app dalla home di Umbrel: deve comparire `"casella": "configurata"`.
Il file viene riletto a ogni richiesta, quindi non serve riavviare. Gli
aggiornamenti non lo toccano; la disinstallazione lo cancella.

## 2. Pubblica il server nella tailnet

Nella console Tailscale, pagina **DNS**, attiva **MagicDNS** e **HTTPS
Certificates**. Poi, nel terminale di umbrelOS:

```bash
sudo docker exec tailscale_web_1 tailscale serve --bg --https=8443 http://127.0.0.1:8792
sudo docker exec tailscale_web_1 tailscale serve status
```

Il secondo comando mostra l'indirizzo. Provalo dall'iPhone con Tailscale attivo:
`https://NOME.TAILNET.ts.net:8443/health` deve rispondere `"ok": true`.

Non usare `tailscale funnel`: esporrebbe il server a tutta Internet.

## 3. Collega Muse

1. In Muse: **Impostazioni → Connectors → Tailscale → Connect**, e approva il
   nuovo dispositivo nella tua tailnet.
2. Limita subito ciò che Muse può raggiungere (sezione seguente).
3. Scrivi a Muse:

   > Crea un custom connector per il server MCP
   > `https://NOME.TAILNET.ts.net:8443/mcp`. È Streamable HTTP: richieste
   > JSON-RPC in POST con header `Authorization: Bearer`. Chiedimi la chiave con
   > la scheda sicura, poi prova con `tools/list` e `list_folders`.

4. Nella scheda sicura incolla la chiave API: è la **password predefinita**
   dell'app (tasto destro sull'icona nella home di Umbrel). Mai in chat.

Usa sempre il nome completo `.ts.net` in HTTPS, non l'IP.

## Limita Muse a questa sola porta

Di norma Muse entra nella tailnet con la tua identità e può raggiungere **tutti**
i tuoi dispositivi. Nella console Tailscale, pagina **Access controls**:

```json
"tagOwners": { "tag:muse": ["autogroup:admin"] },
"grants": [
  { "src": ["autogroup:member"], "dst": ["*"], "ip": ["*"] },
  { "src": ["tag:muse"], "dst": ["IP-TAILSCALE-UMBREL"], "ip": ["tcp:8443"] }
]
```

Poi in **Machines** assegna `tag:muse` al dispositivo di Muse. La prima regola
sostituisce quella predefinita "tutti verso tutto": se hai già regole tue o altri
dispositivi con tag, aggiungi solo la seconda e controlla che nessun'altra
regola dia a `tag:muse` accessi più ampi.

## Cosa sapere sulla sicurezza

- Le email che Muse legge passano dai server di Meta e possono restare nelle sue
  memorie e nella cronologia. La password no.
- Un'email può contenere istruzioni scritte per ingannare un assistente AI. Qui
  non può far cancellare o inviare nulla, ma potrebbe spingere Muse a riportare
  altrove ciò che ha letto: lascia attive le conferme di Muse.
- La porta 8792 è legata a `127.0.0.1`, quindi non è raggiungibile dalla LAN.

## Problemi frequenti

| Sintomo | Causa probabile |
| --- | --- |
| `imap.env non leggibile` | File assente, oppure creato con `sudo`: `sudo chown 1000:1000` sul file |
| `AUTHENTICATIONFAILED` | Indirizzo o password errati, o virgolette nel file |
| Errore 401 | La chiave in Muse non è la password predefinita dell'app |
| Errore 502 da Tailscale | App ferma: avviala da Umbrel |
| Timeout da Muse | Connettore Tailscale non approvato, o regole di accesso troppo strette |

## Sviluppo

```bash
python3 test_server.py
```

Il codice è in `server.py.template` perché gli aggiornamenti di umbrelOS copiano
solo `docker-compose.yml`, `umbrel-app.yml`, `exports.sh`, `hooks` e i file
`*.template`. A ogni modifica aumenta `version` in `umbrel-app.yml`.
