<#
.SYNOPSIS
  Atualizacao simultanea entre DUAS instancias da aplicacao (dois containers,
  duas JVMs, o mesmo PostgreSQL).

.DESCRIPTION
  Faz login nas duas instancias, prepara N requisicoes de reserva para a MESMA
  sala e o MESMO horario, alternando entre app (8080) e app2 (8081), e dispara
  todas ao mesmo tempo. O lock pessimista da linha agenda_lock no PostgreSQL
  serializa o check-then-act: o esperado e 1 reserva aceita (201) e N-1
  rejeitadas por conflito (409), e as duas instancias enxergam a mesma reserva.

  Pre-requisito: docker compose up --build (servicos app e app2 de pe).

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\concorrencia-duas-instancias.ps1
  powershell -ExecutionPolicy Bypass -File scripts\concorrencia-duas-instancias.ps1 -Tentativas 40
#>
param(
    [string[]] $Instancias = @("http://localhost:8080", "http://localhost:8081"),
    [int] $Tentativas = 20,
    [string] $Usuario = "admin@admin",
    [string] $Senha = "praxis123"
)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Net.Http

function Novo-Cliente([string] $base) {
    $handler = New-Object System.Net.Http.HttpClientHandler
    $handler.CookieContainer = New-Object System.Net.CookieContainer
    $handler.AllowAutoRedirect = $true
    $cliente = New-Object System.Net.Http.HttpClient($handler)
    $cliente.BaseAddress = [Uri] $base
    $cliente.Timeout = [TimeSpan]::FromSeconds(60)
    return $cliente
}

function Aguardar-Instancia($cliente, [string] $base) {
    $limite = (Get-Date).AddMinutes(10)
    $proximoAviso = (Get-Date).AddSeconds(30)
    $ultimoErro = "sem resposta HTTP"
    while ((Get-Date) -lt $limite) {
        try {
            $resposta = $cliente.GetAsync("/login").Result
            if ($resposta.IsSuccessStatusCode) {
                $resposta.Dispose()
                return
            }
            $ultimoErro = "HTTP $([int] $resposta.StatusCode)"
            $resposta.Dispose()
        }
        catch {
            $ultimoErro = $_.Exception.GetBaseException().Message
        }
        if ((Get-Date) -ge $proximoAviso) {
            Write-Host "  aguardando $base responder..."
            $proximoAviso = (Get-Date).AddSeconds(30)
        }
        Start-Sleep -Seconds 3
    }
    throw "instancia $base nao ficou pronta em 10 minutos ($ultimoErro). Verifique docker compose logs app2."
}

function Entrar($cliente) {
    $campos = New-Object 'System.Collections.Generic.Dictionary[string,string]'
    $campos["email"] = $Usuario
    $campos["senha"] = $Senha
    $form = New-Object System.Net.Http.FormUrlEncodedContent($campos)
    $resposta = $cliente.PostAsync("/login", $form).Result
    if ($resposta.RequestMessage.RequestUri.AbsolutePath -eq "/login") {
        throw "login recusado em $($cliente.BaseAddress): confira usuario/senha"
    }
    # Token CSRF da sessao: vem na meta csrf-token ou no hidden _csrf das telas.
    $pagina = $cliente.GetStringAsync("/painel/advogados").Result
    $m = [regex]::Match($pagina, 'name="csrf-token"\s+content="([^"]+)"')
    if (-not $m.Success) { $m = [regex]::Match($pagina, 'name="_csrf"\s+value="([^"]+)"') }
    if (-not $m.Success) { throw "token CSRF nao encontrado em $($cliente.BaseAddress)" }
    return $m.Groups[1].Value
}

Write-Host "== Login nas instancias ==" -ForegroundColor Cyan
$clientes = @()
foreach ($base in $Instancias) {
    $c = Novo-Cliente $base
    Aguardar-Instancia $c $base
    $token = Entrar $c
    $clientes += [pscustomobject]@{ Base = $base; Cliente = $c; Csrf = $token }
    Write-Host "  $base ok"
}

$cadastros = $clientes[0].Cliente
$clientesCadastrados = ConvertFrom-Json -InputObject $cadastros.GetStringAsync("/api/clientes").Result
$partesCadastradas = ConvertFrom-Json -InputObject $cadastros.GetStringAsync("/api/partes-contrarias").Result
$clienteDisponivel = $null
foreach ($cliente in $clientesCadastrados) {
    if ($cliente.ativo) {
        $clienteDisponivel = $cliente
        break
    }
}
$parteDisponivel = $null
foreach ($parte in $partesCadastradas) {
    if ($parte.ativa) {
        $parteDisponivel = $parte
        break
    }
}
if ($null -eq $clienteDisponivel) {
    throw "Nenhum cliente ativo cadastrado; cadastre um cliente antes da demonstracao."
}
if ($null -eq $parteDisponivel) {
    throw "Nenhuma parte contraria ativa cadastrada; cadastre uma parte antes da demonstracao."
}
$clienteId = [long] $clienteDisponivel.id
$parteContrariaId = [long] $parteDisponivel.id

$execucao = [guid]::NewGuid().ToString().Substring(0, 8)
$sala = "Sala Demo $execucao"
$inicio = (Get-Date).Date.AddDays(30).AddHours(10)
$fim = $inicio.AddHours(1)
Write-Host ""
Write-Host "== $Tentativas reservas simultaneas para '$sala' em $($inicio.ToString('dd/MM/yyyy HH:mm')) ==" -ForegroundColor Cyan

# Monta todas as requisicoes antes e so depois dispara, para largarem juntas.
$pedidos = @()
for ($i = 0; $i -lt $Tentativas; $i++) {
    $alvo = $clientes[$i % $clientes.Count]
    $corpo = @{
        numeroProcesso   = "DEMO-$execucao-$i"
        clienteId        = $clienteId
        parteContrariaId = $parteContrariaId
        dataHoraInicio   = $inicio.ToString("yyyy-MM-dd'T'HH:mm:ss")
        dataHoraFim      = $fim.ToString("yyyy-MM-dd'T'HH:mm:ss")
        sala             = $sala
        observacoes      = "concorrencia entre instancias"
    } | ConvertTo-Json -Compress
    $req = New-Object System.Net.Http.HttpRequestMessage([System.Net.Http.HttpMethod]::Post, "/api/audiencias")
    $req.Content = New-Object System.Net.Http.StringContent($corpo, [Text.Encoding]::UTF8, "application/json")
    $req.Headers.Add("X-CSRF-Token", $alvo.Csrf)
    $pedidos += [pscustomobject]@{ Numero = $i; Base = $alvo.Base; Cliente = $alvo.Cliente; Requisicao = $req }
}

$relogio = [Diagnostics.Stopwatch]::StartNew()
$tarefas = @()
foreach ($p in $pedidos) { $tarefas += $p.Cliente.SendAsync($p.Requisicao) }
try {
    [System.Threading.Tasks.Task]::WaitAll([System.Threading.Tasks.Task[]] $tarefas)
}
catch [System.AggregateException] {
    # Mostra abaixo a falha de cada pedido junto com os resultados parciais.
}
$relogio.Stop()

$resultados = for ($i = 0; $i -lt $pedidos.Count; $i++) {
    $tarefa = $tarefas[$i]
    if ($tarefa.IsFaulted) {
        $status = 0
        $resposta = ($tarefa.Exception.Flatten().InnerExceptions |
            ForEach-Object { $_.GetBaseException().Message }) -join "; "
    }
    elseif ($tarefa.IsCanceled) {
        $status = 0
        $resposta = "requisicao cancelada"
    }
    else {
        $r = $tarefa.Result
        $status = [int] $r.StatusCode
        $resposta = $r.Content.ReadAsStringAsync().Result
    }
    [pscustomobject]@{
        Pedido    = $pedidos[$i].Numero
        Instancia = $pedidos[$i].Base
        Status    = $status
        Resposta  = $resposta
    }
}

$resultados | Sort-Object Status, Pedido | Format-Table Pedido, Instancia, Status -AutoSize
$resultados | Group-Object Instancia, Status | Sort-Object Name |
    Format-Table @{ n = "Instancia, status"; e = { $_.Name } }, @{ n = "Quantidade"; e = { $_.Count } } -AutoSize

$aceitas = @($resultados | Where-Object Status -eq 201).Count
$conflitos = @($resultados | Where-Object Status -eq 409).Count
$outros = @($resultados | Where-Object { $_.Status -ne 201 -and $_.Status -ne 409 })

Write-Host "Aceitas (201):    $aceitas"
Write-Host "Conflitos (409):  $conflitos"
Write-Host "Outros status:    $($outros.Count)"
Write-Host "Tempo total:      $($relogio.ElapsedMilliseconds) ms"
if ($outros.Count -gt 0) {
    Write-Host ""
    Write-Host "Respostas inesperadas:" -ForegroundColor Yellow
    $outros | ForEach-Object { Write-Host "  #$($_.Pedido) $($_.Instancia) -> $($_.Status): $($_.Resposta)" }
}

# Leitura nas duas instancias: ambas devem ver exatamente a mesma reserva.
Write-Host ""
Write-Host "== O que cada instancia enxerga na sala ==" -ForegroundColor Cyan
$salaUrl = "/api/audiencias/sala/" + [Uri]::EscapeDataString($sala)
foreach ($c in $clientes) {
    $json = $c.Cliente.GetStringAsync($salaUrl).Result | ConvertFrom-Json
    $lista = @($json)
    Write-Host "  $($c.Base): $($lista.Count) audiencia(s) -> $(($lista | ForEach-Object { $_.numeroProcesso }) -join ', ')"
}

Write-Host ""
if ($aceitas -eq 1 -and $conflitos -eq ($Tentativas - 1)) {
    Write-Host "RESULTADO: OK - 1 reserva aceita e $conflitos conflitos rejeitados entre $($clientes.Count) instancias." -ForegroundColor Green
    exit 0
}
Write-Host "RESULTADO: FALHOU - esperado 1 aceita e $($Tentativas - 1) conflitos." -ForegroundColor Red
exit 1
