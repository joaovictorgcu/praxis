#!/usr/bin/env bash
# Validacao de ponta a ponta (HTTP real) do motor de prazos e da geracao de pecas.
#
# Sobe-se a aplicacao (carga de exemplo, H2 em memoria) e roda-se este roteiro: ele
# faz login como advogada, como outro advogado e como chefe, exercita a API e as
# telas e confere cada resposta. Sai com codigo 0 se todas as verificacoes passarem.
#
#   ./mvnw spring-boot:run                       # em outro terminal (ou java -jar target/praxis-*.jar)
#   bash scripts/e2e-prazos-documentos.sh        # Linux, macOS ou Git Bash
#   BASE=http://localhost:8081 bash scripts/e2e-prazos-documentos.sh
#
# Precisa de curl e python (so para ler o JSON da varredura). O roteiro cria prazos
# e pecas: rode contra uma instancia recem-subida, nao contra dados de verdade.
# Saida de referencia: apendice de docs/relatorio-validacao-prazos-documentos.md
set -u
command -v python >/dev/null 2>&1 || python() { python3 "$@"; }
cd "$(mktemp -d)" || exit 1   # os cookies de sessao ficam em arquivos temporarios

# --- sessao por cookie + token CSRF; chamadas REST ---
BASE=${BASE:-http://localhost:8080}
login() { # usuario senha jar
  rm -f "$3"
  curl -s -c "$3" -o /dev/null "$BASE/login"
  local code=$(curl -s -b "$3" -c "$3" -o /dev/null -w "%{http_code}" --data-urlencode "email=$1" --data-urlencode "senha=$2" "$BASE/login")
  local pagina=$(curl -s -b "$3" -c "$3" "$BASE/painel/advogados")
  CSRF=$(echo "$pagina" | grep -o 'name="csrf-token" content="[^"]*"' | head -1 | sed 's/.*content="//;s/"//')
  [ -z "$CSRF" ] && CSRF=$(echo "$pagina" | grep -o 'name="_csrf" value="[^"]*"' | head -1 | sed 's/.*value="//;s/"//')
  echo "login $1 -> $code csrf=${CSRF:0:6}"
}
api() { # jar metodo caminho [json]
  if [ -n "${4:-}" ]; then
    curl -s -b "$1" -X "$2" -H "X-CSRF-Token: $CSRF" -H "Content-Type: application/json" -d "$4" -w "\n[HTTP %{http_code}]\n" "$BASE$3"
  else
    curl -s -b "$1" -X "$2" -H "X-CSRF-Token: $CSRF" -w "\n[HTTP %{http_code}]\n" "$BASE$3"
  fi
}

PASSOU=0; FALHOU=0
ok()   { PASSOU=$((PASSOU+1)); echo "  [OK]    $1"; }
ruim() { FALHOU=$((FALHOU+1)); echo "  [FALHA] $1"; }
confere() { # descricao  texto  trecho-esperado
  if echo "$2" | grep -qF -- "$3"; then ok "$1"; else ruim "$1 (esperava: $3)"; echo "$2" | head -5 | sed 's/^/          /'; fi
}
nao_confere() {
  if echo "$2" | grep -qF -- "$3"; then ruim "$1 (nao deveria conter: $3)"; else ok "$1"; fi
}
campo() { echo "$1" | grep -o "\"$2\":[^,}]*" | head -1 | cut -d: -f2- | tr -d '"'; }
# alerta_de <json da varredura> <descricao do prazo>  ->  "NIVEL dias" (ou vazio se o prazo nao alertou)
alerta_de() { echo "$1" | python -c "
import sys, json
t = sys.stdin.read(); j = json.loads(t[:t.rfind('[HTTP')])
print(' '.join('%s %s' % (a['nivel'], a['diasRestantes']) for a in j['alertas'] if a['prazo'] == sys.argv[1]))" "$2"; }

echo "# E2E Praxis - motor de prazos e geracao de pecas - $(date '+%Y-%m-%d %H:%M:%S %z')"
echo "# base: $BASE | java: $(java -version 2>&1 | head -1)"
login ana.souza@praxis.adv.br praxis123 ana.jar >/dev/null;    CSRF_ANA=$CSRF
login bruno.carvalho@praxis.adv.br praxis123 bruno.jar >/dev/null; CSRF_BRUNO=$CSRF
login admin@praxis.adv.br 123 adm.jar >/dev/null;              CSRF_ADM=$CSRF
PUB=0001234-56.2026.8.17.0001; SIG=0007654-32.2026.8.17.0002

echo; echo "## 1. Motor de prazos"
CSRF=$CSRF_ANA
R=$(api ana.jar POST /api/prazos "{\"numeroProcesso\":\"$PUB\",\"descricao\":\"E2E Contestacao\",\"intimacao\":\"2026-09-04\",\"quantidadeDias\":5,\"fatal\":true,\"regime\":\"DIAS_UTEIS\"}")
confere "criterio 1: 5 dias uteis da intimacao de 04/09/2026 vencem em 14/09/2026 (07/09 e fim de semana nao contam)" "$R" '"vencimento":"2026-09-14"'
R=$(api ana.jar POST /api/prazos "{\"numeroProcesso\":\"$PUB\",\"descricao\":\"E2E Fazenda\",\"intimacao\":\"2026-09-04\",\"quantidadeDias\":5,\"fatal\":true,\"regime\":\"DIAS_UTEIS\",\"prerrogativa\":\"FAZENDA_PUBLICA\"}")
confere "prazo em dobro (art. 183): 10 dias uteis, vence 21/09/2026" "$R" '"vencimento":"2026-09-21"'
R=$(api ana.jar POST /api/prazos "{\"numeroProcesso\":\"$PUB\",\"descricao\":\"E2E Corridos\",\"intimacao\":\"2026-09-04\",\"quantidadeDias\":8,\"fatal\":false,\"regime\":\"DIAS_CORRIDOS\"}")
confere "dias corridos: 8 dias da intimacao de 04/09 caem em 12/09 (sabado) e prorrogam para 14/09" "$R" '"vencimento":"2026-09-14"'

R=$(api ana.jar POST /api/prazos "{\"numeroProcesso\":\"$PUB\",\"descricao\":\"E2E Replica\",\"intimacao\":\"2026-11-27\",\"quantidadeDias\":10,\"fatal\":true,\"regime\":\"DIAS_UTEIS\"}")
PID=$(campo "$R" id); confere "abre prazo de 10 dias uteis (intimacao 27/11): vence 14/12 (08/12 nao conta)" "$R" '"vencimento":"2026-12-14"'
R=$(api ana.jar POST /api/prazos/$PID/suspender '{"inicio":"2026-12-01","motivo":"Convencao das partes (art. 313, II)"}')
confere "suspender desde 01/12: situacao SUSPENSO" "$R" '"situacao":"SUSPENSO"'
R=$(api ana.jar POST /api/prazos/$PID/cumprir)
confere "cumprir prazo suspenso e recusado (409, art. 314)" "$R" '[HTTP 409]'
R=$(api ana.jar POST /api/prazos/$PID/retomar '{"retomada":"2026-12-02"}')
confere "retomar em 02/12: saldo restituido, vence 15/12 (art. 221)" "$R" '"vencimento":"2026-12-15"'
R=$(api ana.jar POST /api/prazos/$PID/dilatar '{"dias":3,"fundamento":"Decisao de 02/12/2026 (art. 139, VI)"}')
confere "dilatar +3: vence 18/12, original continua 14/12" "$R" '"vencimentoOriginal":"2026-12-14","vencimento":"2026-12-18"'
R=$(api ana.jar GET /api/prazos/$PID)
confere "ficha: trilha com ABERTURA, SUSPENSAO, RETOMADA e DILACAO" "$(echo "$R" | grep -o '"tipo":"[A-Z]*"' | tr '\n' ' ')" '"tipo":"ABERTURA" "tipo":"SUSPENSAO" "tipo":"RETOMADA" "tipo":"DILACAO"'
confere "ficha (responsavel logada): podeEncerrar = true" "$R" '"podeEncerrar":true'
CSRF=$CSRF_BRUNO; R=$(api bruno.jar GET /api/prazos/$PID)
confere "ficha (outro advogado): podeEncerrar = false" "$R" '"podeEncerrar":false'
R=$(api bruno.jar POST /api/prazos/$PID/cancelar '{"motivo":"Engano"}')
confere "cancelar por quem nao e responsavel nem chefe: 409 com a regra" "$R" 'ou o chefe do escritório podem cancelar o prazo'
CSRF=$CSRF_ANA; R=$(api ana.jar POST /api/prazos/$PID/cancelar '{"motivo":"Lancado em duplicidade"}')
confere "responsavel cancela" "$R" '"situacao":"CANCELADO"'
CSRF=$CSRF_ADM; R=$(api adm.jar POST /api/prazos/$PID/reabrir '{"motivo":"Cancelado por engano"}')
confere "chefe reabre" "$R" '"situacao":"EM_ABERTO"'

CSRF=$CSRF_ANA
R=$(api ana.jar POST "/api/prazos/varredura?hoje=2026-12-11")
confere "varredura simulando 11/12: E2E Replica (vence 18/12) alerta ATENCAO com 5 dias" "$(alerta_de "$R" "E2E Replica")" 'ATENCAO 5'
confere "varredura: prazo fatal vencido em aberto gera VENCIDO (aviso de perda)" "$(alerta_de "$R" "E2E Contestacao")" 'VENCIDO'
confere "varredura: prazo comum (nao fatal) nao alerta na politica padrao" "[$(alerta_de "$R" "E2E Corridos")]" '[]'
R=$(api ana.jar POST "/api/prazos/varredura?hoje=2026-12-11")
confere "mesma varredura de novo: nenhum alerta repetido (idempotencia por marco)" "$R" '"alertasEmitidos":0'
R=$(api ana.jar POST "/api/prazos/varredura?hoje=2026-12-15")
confere "varredura em 15/12: o mesmo prazo escalona para URGENTE (3 dias)" "$(alerta_de "$R" "E2E Replica")" 'URGENTE 3'
R=$(api ana.jar GET /api/prazos/$PID)
confere "alerta emitido fica na trilha do prazo (evento ALERTA)" "$R" '"tipo":"ALERTA"'
R=$(api ana.jar POST /api/prazos/$PID/cumprir)
confere "cumprir: situacao CUMPRIDO" "$R" '"situacao":"CUMPRIDO"'
R=$(api ana.jar POST "/api/prazos/varredura?hoje=2026-12-17")
confere "prazo cumprido sai da varredura" "[$(alerta_de "$R" "E2E Replica")]" '[]'
R=$(api ana.jar GET "/api/prazos/varreduras?limite=1")
confere "execucao da varredura gravada com quem pediu e a data simulada" "$R" '"dataReferencia":"2026-12-17"'
R=$(api ana.jar POST /api/prazos "{\"numeroProcesso\":\"$PUB\",\"descricao\":\" \",\"intimacao\":\"2026-11-27\",\"quantidadeDias\":0,\"fatal\":true}")
confere "corpo invalido: 400 no formato {erro} dizendo os campos" "$R" 'campo inválido: descricao'
R=$(api ana.jar POST /api/prazos "{\"numeroProcesso\":\"$PUB\",\"descricao\":\"E2E Sem Campos\",\"intimacao\":\"2026-11-27\"}")
confere "campo ausente: 400 citando o campo, sem erro interno do leitor de JSON" "$R" 'campo inválido: fatal é obrigatório (true ou false); quantidadeDias é obrigatória'
R=$(api ana.jar GET /api/prazos/999999); confere "prazo inexistente: 404" "$R" '[HTTP 404]'

echo; echo "## 2. Geracao de pecas"
R=$(curl -s "$BASE/api/documentos/pecas")
confere "catalogo: peticao inicial pede fatos, fundamentos, valorCausa e pedidoPrincipal" "$(echo "$R" | grep -o '"nome":"[A-Za-z]*"' | tr '\n' ' ')" '"nome":"fatos" "nome":"fundamentos" "nome":"valorCausa" "nome":"pedidoPrincipal"'
R=$(api ana.jar POST /api/documentos "{\"numeroProcesso\":\"$PUB\",\"tipo\":\"PETICAO_INICIAL\",\"campos\":{\"fatos\":\"inadimplemento contratual\",\"fundamentos\":\"art. 475 do Codigo Civil\",\"valorCausa\":\"R\$ 50.000,00\",\"pedidoPrincipal\":\"o pagamento do debito\"}}")
DID=$(campo "$R" id); confere "gera peticao inicial (rascunho)" "$R" '"arquivo":"peticao_inicial-0001234-56-2026-8-17-0001.txt"'
H=$(curl -s -D - -o peca.txt -b ana.jar "$BASE/api/documentos/$DID")
confere "download: Content-Type text/plain com charset UTF-8 declarado" "$H" 'Content-Type: text/plain;charset=UTF-8'
confere "download: anexo com nome de arquivo" "$H" 'attachment; filename="peticao_inicial-0001234-56-2026-8-17-0001.txt"'
T=$(cat peca.txt)
confere "peca: enderecamento a comarca do processo" "$T" 'EXCELENTÍSSIMO SENHOR DOUTOR JUIZ DE DIREITO DA COMARCA DE RECIFE.'
confere "peca: ortografia (crase e acento)" "$T" 'vem respeitosamente à presença de Vossa Excelência'
confere "peca: valor da causa informado" "$T" 'Dá-se à causa o valor de R$ 50.000,00.'
confere "peca: pedido principal informado" "$T" 'a procedência integral dos pedidos, com o pagamento do debito;'
confere "peca: assinatura com a OAB do responsavel" "$T" 'OAB PE12345'
R=$(curl -s -o /dev/null -w "%{http_code}" "$BASE/api/documentos/$DID"); confere "download sem login: 401" "$R" '401'
R=$(api ana.jar POST /api/documentos "{\"numeroProcesso\":\"$PUB\"}")
confere "sem tipo e sem modelo: mensagem clara" "$R" 'informe o tipo da peça ou o código de um modelo cadastrado'
R=$(api ana.jar POST /api/documentos "{\"numeroProcesso\":\"$PUB\",\"tipo\":\"PECA_AVULSA\"}")
confere "peca avulsa sem modelo: 400" "$R" 'não tem gerador compilado'
R=$(api ana.jar POST /api/documentos "{\"numeroProcesso\":\"$PUB\",\"tipo\":\"PETICAO_INICIAL\",\"codigoModelo\":\"COBRANCA_ALUGUEL\",\"campos\":{\"valorDivida\":\"R\$ 12.500,00\"}}")
MID=$(campo "$R" id); T=$(curl -s -b ana.jar "$BASE/api/documentos/$MID")
confere "peca por modelo: marcador trocado pelo valor" "$T" 'acumulando R$ 12.500,00'
confere "peca por modelo: dado dos autos sem digitar ({{cliente}})" "$T" 'Construtora Alfa Ltda. celebrou contrato de locação'
confere "peca por modelo: campo nao informado vira lacuna visivel" "$T" '(enderecoImovel a preencher)'
confere "peca por modelo: mantem o esqueleto (assinatura)" "$T" 'Termos em que pede deferimento.'

echo; echo "## 3. Segredo de justica na geracao"
R=$(api ana.jar POST /api/documentos "{\"numeroProcesso\":\"$SIG\",\"tipo\":\"PROCURACAO\",\"campos\":{}}")
confere "OAB sem acesso aos autos nao gera peca em processo sigiloso: 403" "$R" '[HTTP 403]'
confere "a recusa explica o motivo" "$R" 'não tem acesso aos autos'
CSRF=$CSRF_BRUNO; R=$(api bruno.jar POST /api/documentos "{\"numeroProcesso\":\"$SIG\",\"tipo\":\"PROCURACAO\",\"campos\":{\"poderesEspeciais\":\"receber e dar quitacao\"}}")
SID=$(campo "$R" id); confere "o responsavel pelo processo gera normalmente" "$R" '"segredoJustica":true'
CSRF=$CSRF_ANA; R=$(api ana.jar GET /api/documentos/$SID)
confere "OAB nao habilitada nao le a peca sigilosa: 403 (Proxy)" "$R" '[HTTP 403]'
R=$(curl -s -b adm.jar "$BASE/painel/auditoria")
confere "auditoria de acesso registra a geracao negada" "$R" 'Geração de peça negada'
ETIQUETA=$(echo "$R" | tr -d '\n\r' | grep -o 'Geração de peça negada.*' | grep -o 'class="etiqueta [a-z]*">[A-Za-z]*' | head -1)
confere "auditoria mostra a geracao negada com a etiqueta Negado" "$ETIQUETA" 'class="etiqueta vermelha">Negado'

echo; echo "## 4. Texto versionado"
R=$(api ana.jar PUT /api/documentos/$DID/conteudo '{"conteudo":"TEXTO EDITADO\nlinha 2","resumo":"teste e2e"}')
confere "editar: versao 2" "$R" '"versaoAtual":2'
R=$(api ana.jar POST /api/documentos/$DID/regenerar '{"campos":{"valorCausa":"R$ 80.000,00"}}')
confere "regenerar com campo novo: versao 3" "$R" '"versaoAtual":3'
R=$(curl -s -b ana.jar "$BASE/api/documentos/$DID/comparar?de=1&para=3")
confere "comparar v1 x v3: 1 linha incluida e 1 removida (LCS)" "$R" '"incluidas":1,"removidas":1'
R=$(api ana.jar POST /api/documentos/$DID/versoes/1/restaurar)
confere "restaurar v1: vira a versao 4 (historico so cresce)" "$R" '"versaoAtual":4'
R=$(api ana.jar POST /api/documentos/$DID/enviar-revisao)
R=$(api ana.jar PUT /api/documentos/$DID/conteudo '{"conteudo":"x"}')
confere "em revisao o texto nao muda: 409 (State)" "$R" '[HTTP 409]'

echo; echo "## 5. Telas"
R=$(curl -s -b ana.jar "$BASE/painel/documentos")
confere "tela de geracao: campo Valor da Causa (antes inexistente)" "$R" 'name="campo_valorCausa"'
confere "tela de geracao: campo Pedido Principal" "$R" 'name="campo_pedidoPrincipal"'
confere "tela de geracao: campo Qualificacao do Outorgante" "$R" 'name="campo_qualificacaoOutorgante"'
R=$(curl -s -b ana.jar "$BASE/painel")
confere "painel: resumo do dia" "$R" 'sob sua responsabilidade'
R=$(curl -s -b ana.jar "$BASE/painel/prazos/$PID")
confere "ficha do prazo: trilha" "$R" 'Trilha do Prazo'

echo; echo "## Resultado: $PASSOU verificacoes OK, $FALHOU falha(s)"
[ $FALHOU -eq 0 ]
