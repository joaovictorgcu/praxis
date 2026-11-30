<#
.SYNOPSIS
  Tolerancia a falhas da Entrega 2, automatizada e com evidencia gravada:
  derruba o worker e depois o RabbitMQ, gera alertas durante a queda e mostra
  o sistema se recuperando sem perder nem duplicar nada.

.DESCRIPTION
  Para cada cenario:
    1. espera o outbox estar limpo (nada pendente);
    2. derruba o servico (docker compose stop);
    3. confirma que o app continua respondendo (HTTP 200);
    4. roda varreduras com datas simuladas ate gerar alertas novos;
    5. mostra os eventos parados no outbox (e, com o broker fora, as
       tentativas e o erro registrados em cada linha);
    6. religa o servico e mede quanto tempo o outbox leva para drenar;
    7. confere: publicados = entregas e nenhum pendente.
  No fim, anexa os logs do worker do periodo inteiro.

  Tudo o que aparece na tela vai para docs\evidencias\demo-falha-<data>.log.

  Pre-requisito: docker compose up --build -d (app, worker, postgres e rabbitmq de pe).

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\demo-falha.ps1
  powershell -ExecutionPolicy Bypass -File scripts\demo-falha.ps1 -Cenario rabbitmq
#>
param(
    [ValidateSet("worker", "rabbitmq", "ambos")]
    [string] $Cenario = "ambos",
    [string] $Base = "http://localhost:8080",
    [string] $Usuario = "admin@admin",
    [string] $Senha = "praxis123",
    [int] $TimeoutSegundos = 120
)

$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
. "$PSScriptRoot\lib\PraxisDemo.ps1"

$arquivo = Iniciar-Evidencia "demo-falha"
$inicioDemo = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
$script:proximoDia = 1
$falhas = @()

function Aguardar-OutboxLimpo([int] $timeout) {
    $relogio = [Diagnostics.Stopwatch]::StartNew()
    while ($relogio.Elapsed.TotalSeconds -lt $timeout) {
        $e = Estado-Outbox
        if ($e.Pendentes -eq 0 -and $e.Entregas -ge $e.Publicados) { return $relogio.Elapsed.TotalSeconds }
        Start-Sleep -Milliseconds 500
    }
    return -1
}

# Varre datas simuladas novas (cada marco so alerta uma vez) ate gerar alertas.
function Gerar-Alertas($sessao, [int] $minimo = 1) {
    $gerados = 0
    for ($tentativa = 0; $tentativa -lt 30 -and $gerados -lt $minimo; $tentativa++) {
        $data = (Get-Date).Date.AddDays($script:proximoDia).ToString("yyyy-MM-dd")
        $script:proximoDia++
        $r = Enviar $sessao "POST" "/api/prazos/varredura?hoje=$data"
        if ($r.Status -ne 200) { throw "varredura em $data devolveu HTTP $($r.Status): $($r.Corpo)" }
        $n = ($r.Corpo | ConvertFrom-Json).alertasEmitidos
        Registrar "  varredura simulando $data -> $n alerta(s)"
        $gerados += $n
    }
    if ($gerados -lt $minimo) { throw "nenhuma data simulada gerou alertas; recrie o banco (docker compose down -v; up -d)" }
    return $gerados
}

function Conferir-App {
    $c = Novo-ClientePraxis $Base
    $r = $c.GetAsync("/login").Result
    Registrar "  app ($Base/login) -> HTTP $([int] $r.StatusCode)"
    return [int] $r.StatusCode -eq 200
}

function Executar-Cenario([string] $servico, $sessao) {
    Titulo "Cenario: queda do $servico"
    $limpo = Aguardar-OutboxLimpo $TimeoutSegundos
    Registrar "  antes: $(Descrever-Outbox (Estado-Outbox))"
    if ($limpo -lt 0) { throw "o outbox nao estava limpo antes do cenario; confira o worker" }

    Registrar "  docker compose stop $servico"
    docker compose stop $servico 2>&1 | Out-Null
    $quedaEm = Get-Date

    $appVivo = Conferir-App
    $alertas = Gerar-Alertas $sessao
    Start-Sleep -Seconds 3
    $durante = Estado-Outbox
    Registrar "  durante a queda: $(Descrever-Outbox $durante)" "Yellow"
    if ($servico -eq "rabbitmq") {
        Registrar "  tentativas registradas nas linhas pendentes (o worker continua tentando):"
        Invocar-Sql "select left(id, 8), tentativas, coalesce(left(ultimo_erro, 70), '-') from notificacao_outbox where publicado_em is null order by tentativas desc limit 5;" |
            ForEach-Object { Registrar "    $_" }
        docker compose logs --since 30s worker 2>&1 | Select-String "falha ao publicar" | Select-Object -Last 3 |
            ForEach-Object { Registrar "    log worker: $($_.Line.Trim())" }
    }

    Registrar "  docker compose start $servico"
    docker compose start $servico 2>&1 | Out-Null
    $religadoEm = Get-Date
    $drenagem = Aguardar-OutboxLimpo $TimeoutSegundos
    $depois = Estado-Outbox
    Registrar "  depois de religar: $(Descrever-Outbox $depois)" "Green"

    $ok = $appVivo -and $durante.Pendentes -gt 0 -and $drenagem -ge 0 -and
          $depois.Pendentes -eq 0 -and $depois.Entregas -eq $depois.Publicados
    $resumo = "{0}: queda de {1:n0} s, {2} alerta(s) gerados na queda, {3} pendente(s) durante, outbox drenado {4:n1} s apos religar, publicados={5} entregas={6}" -f `
        $servico, ($religadoEm - $quedaEm).TotalSeconds, $alertas, $durante.Pendentes, $drenagem, $depois.Publicados, $depois.Entregas
    if ($ok) { Registrar "  OK - $resumo" "Green" } else { Registrar "  FALHOU - $resumo" "Red" }
    return [pscustomobject]@{ Ok = $ok; Resumo = $resumo }
}

Titulo "Ambiente"
docker compose ps --format "table {{.Service}}\t{{.State}}\t{{.Status}}" 2>&1 | ForEach-Object { Registrar "  $_" }
$sessao = Entrar-Praxis $Base $Usuario $Senha
Registrar "  login ok em $Base"

Titulo "Fluxo normal (alerta -> outbox -> RabbitMQ -> entrega)"
Gerar-Alertas $sessao | Out-Null
$t = Aguardar-OutboxLimpo $TimeoutSegundos
Registrar "  entregue em $([Math]::Round($t, 1)) s: $(Descrever-Outbox (Estado-Outbox))"
Registrar "  latencia criado->entregue dos ultimos eventos (ms):"
Invocar-Sql "select round(avg(extract(epoch from e.entregue_em - o.criado_em) * 1000)), round(max(extract(epoch from e.entregue_em - o.criado_em) * 1000)) from notificacao_entrega e join notificacao_outbox o on o.id = e.evento_id where o.criado_em > now() - interval '2 minutes';" |
    ForEach-Object { $p = $_.Split("|"); Registrar "    media=$($p[0]) max=$($p[1])" }

$resultados = @()
if ($Cenario -in @("worker", "ambos")) { $resultados += Executar-Cenario "worker" $sessao }
if ($Cenario -in @("rabbitmq", "ambos")) { $resultados += Executar-Cenario "rabbitmq" $sessao }

Titulo "Conferencia final"
$duplicadas = (Invocar-Sql "select count(*) - count(distinct evento_id) from notificacao_entrega;")[0]
$orfas = (Invocar-Sql "select count(*) from notificacao_outbox o where o.publicado_em is not null and not exists (select 1 from notificacao_entrega e where e.evento_id = o.id);")[0]
$dlq = docker compose exec -T rabbitmq rabbitmqctl list_queues name messages 2>&1 | Select-String "praxis"
Registrar "  entregas duplicadas: $duplicadas | publicados sem entrega: $orfas"
$dlq | ForEach-Object { Registrar "  fila: $($_.Line.Trim())" }

Titulo "Log do worker durante a demonstracao"
docker compose logs --no-color --since $inicioDemo worker 2>&1 |
    Select-String "publicada|falha ao publicar|entregue|redelivery|Started|Shutting|connect" |
    ForEach-Object { Add-Content -Path $arquivo -Value $_.Line -Encoding UTF8 }
Registrar "  (linhas relevantes do worker anexadas ao arquivo de evidencia)"

Titulo "Resultado"
$resultados | ForEach-Object { Registrar "  $(if ($_.Ok) { 'OK    ' } else { 'FALHOU' }) $($_.Resumo)" }
Registrar "  evidencia: $arquivo"
if (($resultados | Where-Object { -not $_.Ok }).Count -gt 0 -or $duplicadas -ne "0" -or $orfas -ne "0") { exit 1 }
exit 0
