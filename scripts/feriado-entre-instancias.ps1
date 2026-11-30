<#
.SYNOPSIS
  Consistencia do calendario entre instancias: feriado cadastrado no app (8080)
  tem que valer no app2 (8081) sem reiniciar nada.

.DESCRIPTION
  Cada instancia guarda os feriados em cache (o calendario pergunta dia a dia).
  O cache confere a assinatura da tabela no banco a cada 1 s
  (praxis.feriados.cache-verificacao-ms), entao a outra instancia enxerga a
  mudanca em ate ~1 s. O script mede esse atraso no cadastro e na remocao.

  Pre-requisito: docker compose up --build -d.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\feriado-entre-instancias.ps1
#>
param(
    [string] $Escrita = "http://localhost:8080",
    [string] $Leitura = "http://localhost:8081",
    [string] $Usuario = "admin@admin",
    [string] $Senha = "praxis123",
    [int] $TimeoutSegundos = 10
)

$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
. "$PSScriptRoot\lib\PraxisDemo.ps1"
$arquivo = Iniciar-Evidencia "feriado-entre-instancias"

$a = Entrar-Praxis $Escrita $Usuario $Senha
$b = Entrar-Praxis $Leitura $Usuario $Senha

# Uma quarta-feira distante, que nao seja feriado: so o cadastro de agora muda o resultado.
$dia = (Get-Date).Date.AddDays(500)
while ($dia.DayOfWeek -ne "Wednesday") { $dia = $dia.AddDays(1) }
$data = $dia.ToString("yyyy-MM-dd")

function DiaUtil-Em($sessao) {
    $r = Enviar $sessao "GET" "/api/feriados/dia-util?data=$data"
    return ($r.Corpo | ConvertFrom-Json).diaUtil
}

function Esperar-Em($sessao, [bool] $esperado) {
    $relogio = [Diagnostics.Stopwatch]::StartNew()
    while ($relogio.Elapsed.TotalSeconds -lt $TimeoutSegundos) {
        if ((DiaUtil-Em $sessao) -eq $esperado) { return $relogio.Elapsed.TotalMilliseconds }
        Start-Sleep -Milliseconds 100
    }
    return -1
}

Titulo "Antes: $data e dia util nas duas instancias"
Registrar "  $Escrita diaUtil=$(DiaUtil-Em $a) | $Leitura diaUtil=$(DiaUtil-Em $b)"

Titulo "Cadastro do feriado em $Escrita"
$corpo = @{ descricao = "Feriado demo entre instancias"; data = $data; repeteTodoAno = $false; nivel = "NACIONAL"; abrangencia = $null } | ConvertTo-Json -Compress
$r = Enviar $a "POST" "/api/feriados" $corpo
if ($r.Status -ne 200) { throw "cadastro devolveu HTTP $($r.Status): $($r.Corpo)" }
$id = ($r.Corpo | ConvertFrom-Json).id
Registrar "  feriado id=$id cadastrado"
Registrar "  $Escrita (quem gravou) diaUtil=$(DiaUtil-Em $a)"
$msCadastro = Esperar-Em $b $false
Registrar "  $Leitura passou a ver o feriado em $([Math]::Round($msCadastro)) ms" "Yellow"

Titulo "Remocao do feriado em $Escrita"
$r = Enviar $a "DELETE" "/api/feriados/$id"
Registrar "  DELETE -> HTTP $($r.Status)"
$msRemocao = Esperar-Em $b $true
Registrar "  $Leitura deixou de ver o feriado em $([Math]::Round($msRemocao)) ms" "Yellow"

Titulo "Resultado"
$ok = $msCadastro -ge 0 -and $msRemocao -ge 0
if ($ok) {
    Registrar "OK - a outra instancia acompanhou cadastro ($([Math]::Round($msCadastro)) ms) e remocao ($([Math]::Round($msRemocao)) ms); limite configurado: 1000 ms." "Green"
} else {
    Registrar "FALHOU - a outra instancia nao acompanhou em $TimeoutSegundos s." "Red"
}
Registrar "evidencia: $arquivo"
if ($ok) { exit 0 } else { exit 1 }
