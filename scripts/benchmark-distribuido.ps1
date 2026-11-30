<#
.SYNOPSIS
  Benchmark do sistema DISTRIBUIDO (compose de pe): vazao e latencia HTTP com 1
  e com 2 instancias, para leitura e para escrita, e a latencia do caminho
  assincrono outbox -> RabbitMQ -> entrega.

.DESCRIPTION
  Metodologia
    - Leitura: GET /api/prazos/agenda (consulta ao PostgreSQL + calendario).
    - Escrita: POST /api/audiencias, cada pedido numa sala diferente (nenhum
      conflito de regra), passando pelo lock global agenda_lock.
    - Cada medida roda com 1 instancia (8080) e com 2 (8080 + 8081, pedidos
      alternados), mesma concorrencia e mesmo total de pedidos, depois de um
      aquecimento descartado. Repete -Repeticoes vezes e reporta a mediana.
    - Assincrono: roda varreduras ate gerar alertas e mede, no banco, o tempo
      entre a gravacao no outbox (criado_em) e a entrega (entregue_em).
  O que esperar
    - Leitura escala com a segunda instancia ate o PostgreSQL virar o limite.
    - Escrita de audiencia NAO escala: o lock pessimista global serializa as
      reservas de todas as instancias. E o preco da consistencia forte.

  Resultado na tela e em docs\evidencias\benchmark-distribuido-<data>.log.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\benchmark-distribuido.ps1
  powershell -ExecutionPolicy Bypass -File scripts\benchmark-distribuido.ps1 -Pedidos 1000 -Concorrencia 32
#>
param(
    [string[]] $Instancias = @("http://localhost:8080", "http://localhost:8081"),
    [int] $Pedidos = 400,
    [int] $Concorrencia = 16,
    [int] $Repeticoes = 3,
    [string] $Usuario = "admin@admin",
    [string] $Senha = "praxis123"
)

$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
. "$PSScriptRoot\lib\PraxisDemo.ps1"
$arquivo = Iniciar-Evidencia "benchmark-distribuido"

$sessoes = @($Instancias | ForEach-Object { Entrar-Praxis $_ $Usuario $Senha })
$execucao = [guid]::NewGuid().ToString().Substring(0, 6)
$script:contadorSala = 0

function Medir([string] $tipo, [int] $nInstancias) {
    $alvo = $sessoes[0..($nInstancias - 1)]
    $fabrica = [Func[int, Tuple[System.Net.Http.HttpClient, System.Net.Http.HttpRequestMessage]]] {
        param($i)
        $s = $alvo[$i % $alvo.Count]
        if ($tipo -eq "leitura") {
            $req = Nova-Requisicao $s "GET" "/api/prazos/agenda"
        } else {
            # a fabrica roda na thread do PowerShell (so o envio e assincrono)
            $script:contadorSala++
            $n = $script:contadorSala
            $inicio = (Get-Date).Date.AddDays(60 + ($n % 300)).AddHours(9)
            $json = @{
                numeroProcesso  = "BENCH-$execucao-$n"
                nomeParteAutora = "Parte $n"
                dataHoraInicio  = $inicio.ToString("yyyy-MM-dd'T'HH:mm:ss")
                dataHoraFim     = $inicio.AddHours(1).ToString("yyyy-MM-dd'T'HH:mm:ss")
                sala            = "Sala Bench $execucao-$n"
                observacoes     = "benchmark distribuido"
            } | ConvertTo-Json -Compress
            $req = Nova-Requisicao $s "POST" "/api/audiencias" $json
        }
        return [Tuple]::Create($s.Cliente, $req)
    }

    # aquecimento descartado
    [PraxisCarga]::Executar([Math]::Min(50, $Pedidos), $Concorrencia, $fabrica) | Out-Null

    $rodadas = @()
    for ($r = 0; $r -lt $Repeticoes; $r++) {
        $res = [PraxisCarga]::Executar($Pedidos, $Concorrencia, $fabrica)
        $erros = @($res.Status | Where-Object { $_ -lt 200 -or $_ -ge 300 }).Count
        $rodadas += [pscustomobject]@{
            Vazao = $Pedidos / ($res.DuracaoTotalMs / 1000.0)
            P50   = Percentil $res.LatenciasMs 50
            P95   = Percentil $res.LatenciasMs 95
            Erros = $erros
        }
    }
    $mediana = $rodadas | Sort-Object Vazao | Select-Object -Index ([int][Math]::Floor($rodadas.Count / 2))
    $linha = "{0,-8} {1} inst.  vazao={2,7:n1} req/s  p50={3,7:n1} ms  p95={4,7:n1} ms  erros={5}" -f `
        $tipo, $nInstancias, $mediana.Vazao, $mediana.P50, $mediana.P95, ($rodadas | Measure-Object Erros -Sum).Sum
    Registrar "  $linha"
    return $mediana
}

Titulo "Metodologia"
Registrar "  pedidos por rodada=$Pedidos  concorrencia=$Concorrencia  repeticoes=$Repeticoes (mediana)  aquecimento=50 pedidos descartados"
docker compose ps --format "table {{.Service}}\t{{.State}}" 2>&1 | ForEach-Object { Registrar "  $_" }
Registrar "  docker: $((docker info --format '{{.NCPU}} CPUs, {{.MemTotal}} bytes de memoria, {{.ServerVersion}}' 2>&1))"

Titulo "HTTP com 1 e 2 instancias (mediana de $Repeticoes rodadas)"
$l1 = Medir "leitura" 1
$l2 = Medir "leitura" $sessoes.Count
$e1 = Medir "escrita" 1
$e2 = Medir "escrita" $sessoes.Count
Registrar ""
Registrar ("  ganho da 2a instancia: leitura {0:n2}x | escrita {1:n2}x" -f ($l2.Vazao / $l1.Vazao), ($e2.Vazao / $e1.Vazao)) "Yellow"

Titulo "Caminho assincrono: outbox -> RabbitMQ -> entrega"
$antes = (Invocar-Sql "select count(*) from notificacao_outbox;")[0]
$gerados = 0
for ($d = 1; $d -le 30 -and $gerados -lt 20; $d++) {
    $data = (Get-Date).Date.AddDays(200 + $d).ToString("yyyy-MM-dd")
    $r = Enviar $sessoes[0] "POST" "/api/prazos/varredura?hoje=$data"
    $gerados += ($r.Corpo | ConvertFrom-Json).alertasEmitidos
}
Start-Sleep -Seconds 5
$lat = (Invocar-Sql @"
select count(*),
       round(percentile_cont(0.5) within group (order by extract(epoch from e.entregue_em - o.criado_em) * 1000)),
       round(percentile_cont(0.95) within group (order by extract(epoch from e.entregue_em - o.criado_em) * 1000)),
       round(max(extract(epoch from e.entregue_em - o.criado_em) * 1000))
  from notificacao_entrega e join notificacao_outbox o on o.id = e.evento_id
 where o.criado_em > now() - interval '2 minutes';
"@)[0].Split("|")
Registrar "  $gerados alerta(s) gerados; $($lat[0]) entregues: criado->entregue p50=$($lat[1]) ms p95=$($lat[2]) ms max=$($lat[3]) ms"
Registrar "  (o piso e o intervalo de polling do outbox, 1000 ms: praxis.outbox.poll-interval-ms)"

Titulo "Fases da varredura no worker/app (log 'varredura:')"
docker compose logs --no-color --since 5m app 2>&1 | Select-String "varredura: prazos=" | Select-Object -Last 3 |
    ForEach-Object { Registrar "  $(($_.Line -split '\|')[-1].Trim())" }

Registrar ""
Registrar "evidencia: $arquivo"
Registrar "Para limpar as audiencias de benchmark: docker compose down -v; docker compose up -d"
