# Architecture
```mermaid
flowchart LR
  Caller[Any basic phone] -->|PSTN| Twilio[Twilio number]
  Twilio -->|POST /voice TwiML| Server[LabLink server<br/>stdlib Python]
  Server -->|ConversationRelay WS /relay| Core[Deterministic dialogue core<br/>EN/FR/Pidgin, safety in code]
  Core -->|status only| LIS[(Lab LIS API<br/>production)]
  Core -->|OTP gate| Verify[Twilio Verify<br/>fake locally]
  Core -->|handoff + warm SMS summary| Human[Lab team Dial]
  Server -->|SMS/WhatsApp templates| Msg[Twilio Messaging]
  Server --> Metrics[/dashboard p50/p95<br/>cost, escalation, language/]
  MCP[MCP lab tools stub] --> Core
```
Degradation: provider failover chain (STT/TTS/LLM), retry queue, DTMF fallback
(1 results / 2 booking / 3 preparation / 0 agent), SMS fallback for outbound
alerts in quiet hours (21:00-07:00 Africa/Douala) or answering-machine.
