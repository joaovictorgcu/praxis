<#
  Funcoes compartilhadas pelos scripts da Entrega 2 (dot-source):
    . "$PSScriptRoot\lib\PraxisDemo.ps1"

  - Novo-ClientePraxis / Entrar-Praxis: sessao HTTP com cookie e token CSRF.
  - Invocar-Sql: consulta no PostgreSQL do compose (docker compose exec).
  - Iniciar-Evidencia / Registrar: grava tudo o que aparece na tela num arquivo
    em docs/evidencias, para anexar ao relatorio.
  - [PraxisCarga]::Executar: dispara requisicoes concorrentes e mede a latencia
    de cada uma (em C#, porque o PowerShell 5.1 nao mede latencia por tarefa).
#>

Add-Type -AssemblyName System.Net.Http

if (-not ("PraxisCarga" -as [type])) {
    Add-Type -ReferencedAssemblies System.Net.Http -TypeDefinition @"
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Net.Http;
using System.Threading;
using System.Threading.Tasks;

public class ResultadoCarga {
    public double[] LatenciasMs;
    public int[] Status;
    public double DuracaoTotalMs;
}

public static class PraxisCarga {
    // fabrica(i) devolve o cliente e a requisicao do pedido i.
    public static ResultadoCarga Executar(int total, int concorrencia,
            Func<int, Tuple<HttpClient, HttpRequestMessage>> fabrica) {
        var latencias = new double[total];
        var status = new int[total];
        var limite = new SemaphoreSlim(concorrencia);
        var tarefas = new List<Task>();
        var relogio = Stopwatch.StartNew();
        for (int i = 0; i < total; i++) {
            int n = i;
            limite.Wait();
            var par = fabrica(n);
            var cron = Stopwatch.StartNew();
            tarefas.Add(par.Item1.SendAsync(par.Item2).ContinueWith(t => {
                cron.Stop();
                latencias[n] = cron.Elapsed.TotalMilliseconds;
                status[n] = t.IsFaulted ? -1 : (int) t.Result.StatusCode;
                if (!t.IsFaulted) t.Result.Dispose();
                limite.Release();
            }));
        }
        Task.WaitAll(tarefas.ToArray());
        relogio.Stop();
        return new ResultadoCarga { LatenciasMs = latencias, Status = status,
                                    DuracaoTotalMs = relogio.Elapsed.TotalMilliseconds };
    }
}
"@
}

$script:ArquivoEvidencia = $null

function Iniciar-Evidencia([string] $nome) {
    $raiz = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
    $pasta = Join-Path $raiz "docs\evidencias"
    if (-not (Test-Path $pasta)) { New-Item -ItemType Directory -Path $pasta | Out-Null }
    $script:ArquivoEvidencia = Join-Path $pasta ("{0}-{1}.log" -f $nome, (Get-Date -Format "yyyyMMdd-HHmmss"))
    Registrar "# $nome - $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz')"
    Registrar "# maquina: $env:COMPUTERNAME | $([Environment]::OSVersion.VersionString) | $([Environment]::ProcessorCount) processadores"
    return $script:ArquivoEvidencia
}

function Registrar([string] $texto = "", [string] $cor = "") {
    if ($cor) { Write-Host $texto -ForegroundColor $cor } else { Write-Host $texto }
    if ($script:ArquivoEvidencia) {
        Add-Content -Path $script:ArquivoEvidencia -Value $texto -Encoding UTF8
    }
}

function Titulo([string] $texto) {
    Registrar ""
    Registrar "== $texto ==" "Cyan"
}

function Novo-ClientePraxis([string] $base) {
    $handler = New-Object System.Net.Http.HttpClientHandler
    $handler.CookieContainer = New-Object System.Net.CookieContainer
    $handler.AllowAutoRedirect = $true
    $cliente = New-Object System.Net.Http.HttpClient($handler)
    $cliente.BaseAddress = [Uri] $base
    $cliente.Timeout = [TimeSpan]::FromSeconds(60)
    return $cliente
}

# Devolve @{ Base; Cliente; Csrf } ja autenticado.
function Entrar-Praxis([string] $base, [string] $usuario, [string] $senha) {
    $cliente = Novo-ClientePraxis $base
    $campos = New-Object 'System.Collections.Generic.Dictionary[string,string]'
    $campos["email"] = $usuario
    $campos["senha"] = $senha
    $resposta = $cliente.PostAsync("/login", (New-Object System.Net.Http.FormUrlEncodedContent($campos))).Result
    if ($resposta.RequestMessage.RequestUri.AbsolutePath -eq "/login") {
        throw "login recusado em ${base}: confira usuario/senha"
    }
    $pagina = $cliente.GetStringAsync("/painel/advogados").Result
    $m = [regex]::Match($pagina, 'name="csrf-token"\s+content="([^"]+)"')
    if (-not $m.Success) { $m = [regex]::Match($pagina, 'name="_csrf"\s+value="([^"]+)"') }
    if (-not $m.Success) { throw "token CSRF nao encontrado em $base" }
    return [pscustomobject]@{ Base = $base; Cliente = $cliente; Csrf = $m.Groups[1].Value }
}

function Nova-Requisicao($sessao, [string] $metodo, [string] $caminho, [string] $json = $null) {
    $req = New-Object System.Net.Http.HttpRequestMessage((New-Object System.Net.Http.HttpMethod($metodo)), $caminho)
    if ($json) {
        $req.Content = New-Object System.Net.Http.StringContent($json, [Text.Encoding]::UTF8, "application/json")
    }
    if ($metodo -ne "GET") { $req.Headers.Add("X-CSRF-Token", $sessao.Csrf) }
    return $req
}

# Envia e devolve @{ Status; Corpo }.
function Enviar($sessao, [string] $metodo, [string] $caminho, [string] $json = $null) {
    $r = $sessao.Cliente.SendAsync((Nova-Requisicao $sessao $metodo $caminho $json)).Result
    return [pscustomobject]@{ Status = [int] $r.StatusCode; Corpo = $r.Content.ReadAsStringAsync().Result }
}

# Consulta no PostgreSQL do compose; devolve as linhas (formato psql -At, separador |).
function Invocar-Sql([string] $sql) {
    $saida = docker compose exec -T postgres psql -U praxis -d praxis -At -F "|" -c $sql 2>&1
    if ($LASTEXITCODE -ne 0) { throw "psql falhou: $saida" }
    return @($saida | Where-Object { $_ -ne "" })
}

function Estado-Outbox {
    $l = (Invocar-Sql "select count(*), count(publicado_em), count(*) - count(publicado_em), (select count(*) from notificacao_entrega) from notificacao_outbox;")[0].Split("|")
    return [pscustomobject]@{ Total = [int] $l[0]; Publicados = [int] $l[1]; Pendentes = [int] $l[2]; Entregas = [int] $l[3] }
}

function Descrever-Outbox($e) {
    return "outbox total=$($e.Total) publicados=$($e.Publicados) pendentes=$($e.Pendentes) | entregas=$($e.Entregas)"
}

function Percentil([double[]] $valores, [double] $p) {
    if ($valores.Count -eq 0) { return 0 }
    $ordenados = $valores | Sort-Object
    $indice = [Math]::Min($ordenados.Count - 1, [Math]::Max(0, [Math]::Ceiling($p / 100.0 * $ordenados.Count) - 1))
    return [double] $ordenados[$indice]
}
