$env:Path += ";C:\Program Files\MiniZinc"
$raiz = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $raiz

$archivos = Get-ChildItem "$raiz\Pruebas\MinPol*.dzn" |
  Sort-Object { [int]($_.BaseName -replace '\D','') }

$filas = foreach ($f in $archivos) {
  Write-Host -NoNewline "Ejecutando $($f.Name)... "
  $salida = minizinc --solver highs --time-limit 15000 "$raiz\Proyecto.mzn" $f.FullName 2>&1
  $linea = ($salida | Select-String "POLARIZACION_MINIMA" | Select-Object -Last 1).Line

  if (-not $linea) {
    $tempDzn = Join-Path $env:TEMP "$($f.BaseName)_norm.dzn"
    $contenido = Get-Content $f.FullName -Raw
    $contenido = $contenido -replace '(?m)^\s*(c|C)\s*=', 'costo ='
    $contenido = $contenido -replace '(?m)^\s*(maxM|maxmovs)\s*=', 'MaxMovs ='
    Set-Content -Path $tempDzn -Value $contenido -NoNewline

    $salida = minizinc --solver highs --time-limit 15000 "$raiz\Proyecto.mzn" $tempDzn 2>&1
    Remove-Item $tempDzn -Force -ErrorAction SilentlyContinue
    $linea = ($salida | Select-String "POLARIZACION_MINIMA" | Select-Object -Last 1).Line
  }

  if ($linea -and ($linea -match "=\s*([-+]?[0-9]*\.?[0-9]+([eE][-+]?[0-9]+)?)")) {
    $num = [double]$Matches[1]
    $val = $num.ToString("0.000", [System.Globalization.CultureInfo]::InvariantCulture).Replace('.', ',')
    Write-Host "$val" -ForegroundColor Green
  } else {
    $msg = ($salida | Where-Object { $_ -and ($_ -notmatch '^% ') } | Select-Object -Last 1)
    $val = if ($msg) { "ERROR: $msg" } else { "SIN_SOLUCION" }
    Write-Host "$val" -ForegroundColor Yellow
  }

  [PSCustomObject]@{
    Prueba           = "$($f.BaseName).mpl"
    'Valor Solución' = $val
  }
}

$filas | Format-Table -AutoSize -Wrap
$filas | Export-Csv -Path "$raiz\Pruebas\tabla_resultados.csv" -NoTypeInformation -Delimiter ";" -Encoding UTF8