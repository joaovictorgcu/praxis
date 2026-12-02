# Roteiro da demonstração — motor de prazos e geração de peças

Oito passos, na ordem em que as coisas acontecem para o advogado. É a mesma sequência usada
para tirar as capturas dos slides ([`capturas.mjs`](capturas.mjs)), então cada resultado
esperado abaixo já foi visto na aplicação. Tempo: de 6 a 8 minutos.

## Antes de começar

```powershell
.\mvnw.cmd spring-boot:run        # H2 em memória + carga de exemplo
```

Abrir `http://localhost:8080`. Usuários e senhas de exemplo estão no [`README.md`](../../README.md)
(Ana é a advogada; `admin` é o chefe). Cada subida da aplicação recomeça com a carga de exemplo.

As datas abaixo valem para uma apresentação entre **02/12/2026 e 20/01/2027**. Fora dessa
janela, troque a intimação por um dia útil recente: a suspensão não pode ser futura nem
anterior à intimação, e a dilação só cabe antes de o prazo vencer.

## Passos

| # | O que fazer | O que deve aparecer | Slide com a captura |
|---|---|---|---|
| 1 | Entrar como Ana (`ana.souza@praxis.adv.br`). | Painel do dia: cartões de resumo, próximos prazos, avisos. | — |
| 2 | Processos → `0001234-56.2026.8.17.0001` → **Abrir Prazo**: descrição "Contestação", intimação 27/11/2026, 15 dias, dias úteis, prazo fatal. | "Prazo aberto: vence em 21/01/2027". 08/12 é feriado da comarca de Recife e de 20/12 a 20/01 é recesso. | "Abrir prazo: do formulário à tabela" |
| 3 | Abrir a ficha do prazo. **Suspender** desde 01/12/2026 (motivo: convenção das partes). **Retomar** em 02/12/2026. **Dilatar** 2 dias (fundamento: decisão, CPC art. 139, VI). Rolar até a trilha. | Suspenso: saldo de 14 dias úteis. Retomado: vence 22/01/2027. Dilatado: 26/01/2027. O vencimento original continua 21/01/2027. A trilha mostra os quatro fatos, com autor. | "Suspender, retomar e dilatar" |
| 4 | Agenda → **Simular Data**: uma data alguns dias à frente (na captura, 11/12/2026) → varrer. Varrer de novo com a mesma data. | 1ª vez: mensagem com quantos prazos foram avaliados e quantos alertas saíram; os avisos aparecem no painel. 2ª vez: nenhum alerta repetido. | "Agenda e painel do dia" |
| 5 | Documentos → processo `0001234-56.2026.8.17.0001`, tipo Petição inicial, preencher os quatro campos → **Gerar Peça**. Depois **Baixar .txt**. | "Peça #N gerada como rascunho." e o texto na tela, com acentos. O arquivo baixado se chama `peticao_inicial-0001234-56-2026-8-17-0001.txt`. | "O resultado: a peça na tela e o arquivo baixado" |
| 6 | Abrir a ficha da peça → **Regenerar** com Valor da Causa "R$ 80.000,00" → **Comparar** a v1 com a atual. | Versão nova, origem "Regeneração". Na comparação: 1 linha incluída e 1 removida (a do valor da causa). | "Texto versionado" |
| 7 | Documentos → processo `0007654-32.2026.8.17.0002` (sigiloso, do Bruno), tipo Procuração → **Gerar Peça**. | Mensagem em vermelho: o processo está em segredo de justiça e a OAB PE12345 não tem acesso aos autos. Nenhuma peça é criada. | "Segredo de justiça" |
| 8 | Sair. Entrar como chefe (`admin@praxis.adv.br`) → **Auditoria de Acesso**. | Primeira linha: "Geração de peça negada", OAB PE12345, resultado **Negado**, com o motivo. | "Segredo de justiça" |

## O que dizer em cada passo (uma frase)

1. "Esta é a primeira tela do advogado: o que vence, o que é meu e o que o motor já avisou."
2. "Eu não digito o vencimento: o motor conta os dias úteis pelo calendário do foro."
3. "Cada fato muda o vencimento vigente e fica na trilha; o vencimento original nunca muda."
4. "A varredura é a mesma que roda às 7h; rodar duas vezes não repete o aviso."
5. "A peça nasce em memória, é gravada no banco e sai como texto; os campos vêm do gerador."
6. "Nada se perde: regenerar cria uma versão nova, e eu comparo linha a linha."
7. "Em processo sigiloso, só gera quem pode ler os autos."
8. "E a tentativa negada fica registrada para o chefe."

## Se a demonstração falhar

| Problema | O que fazer |
|---|---|
| Porta 8080 ocupada | `.\mvnw.cmd spring-boot:run "-Dspring-boot.run.arguments=--server.port=8081"` e usar `http://localhost:8081`. |
| A aplicação não sobe | Seguir pelos slides: cada passo tem a captura real. No slide "Roteiro da demonstração", o botão **captura** de cada passo leva ao slide certo. |
| Um dado ficou alterado (prazo já cumprido, peça em revisão) | Reiniciar a aplicação: o H2 em memória volta à carga de exemplo. |
| A suspensão ou a dilação é recusada por causa da data | Ler a mensagem em voz alta — é a regra do domínio aparecendo — e refazer com uma intimação de um dia útil recente. |
| Pouco tempo | Fazer só os passos 2, 5 e 7: a contagem, a geração e o sigilo. |
| Sem projetor ou sem rede | O PDF é autossuficiente: sumário clicável, marcadores e as capturas reais. |

## Conferência rápida sem interface

Com a aplicação no ar, em outro terminal (Git Bash, Linux ou macOS):

```bash
bash scripts/e2e-prazos-documentos.sh
```

Saída esperada: `Resultado: 58 verificacoes OK, 0 falha(s)`.
