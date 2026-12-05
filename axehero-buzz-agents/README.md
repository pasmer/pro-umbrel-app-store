# Buzz Agents per umbrelOS

Runner headless per mantenere Fizz, Honey e Pollen online su Umbrel. Si collega
al **Buzz Relay ufficiale** installato dallo store Umbrel; non installa né
gestisce un relay. Usa `buzz-acp` upstream e OmniRoute come endpoint
OpenAI-compatible.

## Configurazione

Dopo l'installazione modifica:

```text
~/umbrel/app-data/axehero-buzz-agents/config/agents.env
```

Imposta almeno:

- `BUZZ_RELAY_URL`: URL completo del relay mostrato nella pagina di
  configurazione dell'app **Buzz Relay** (normalmente `wss://...`);
- `BUZZ_AGENT_OWNER`: pubkey esadecimale dell'owner della community Buzz;
- `OMNIROUTE_API_KEY`: chiave API OmniRoute;
- `OMNIROUTE_BASE_URL`: endpoint OpenAI-compatible raggiungibile dal container;
- almeno una delle chiavi `FIZZ_PRIVATE_KEY`, `HONEY_PRIVATE_KEY`,
  `POLLEN_PRIVATE_KEY`.

Il relay ufficiale autentica gli agenti con NIP-42. Non copiare la chiave
privata del relay e normalmente lascia `BUZZ_API_TOKEN` vuoto. Le chiavi
private Nostr degli agenti sono credenziali distinte: aggiungi le rispettive
identità alla community e ai canali usando il client Buzz.

Il runner usa `owner-only`: `BUZZ_AGENT_OWNER` deve corrispondere al proprietario
della community. Per configurazioni precedenti è ancora accettato
`FIZZ_AGENT_OWNER` come ripiego.

Lascia vuota la chiave privata di un agente per disabilitarlo. I binari upstream
ARM64 vengono compilati al primo avvio e conservati in `app-data`; può richiedere
tempo e spazio temporaneo. Per dettagli e migrazione, vedi [SETUP.md](SETUP.md).

```bash
docker ps --filter name=axehero-buzz-agents
docker logs -f axehero-buzz-agents_agent_runner_1
```

Non inserire mai chiavi private o API key nel repository.
