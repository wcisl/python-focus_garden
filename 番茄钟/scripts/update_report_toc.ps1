# 用本机 Word 打开报告：更新目录域与全部域，保存 docx 并导出同名 PDF
param(
    [string]$Docx = (Join-Path $PSScriptRoot "..\docs\专注花园番茄钟实训报告.docx")
)
$Docx = (Resolve-Path -LiteralPath $Docx).Path
$Pdf = [System.IO.Path]::ChangeExtension($Docx, ".pdf")
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $d = $word.Documents.Open($Docx, $false, $false)
    $d.Fields.Update() | Out-Null
    foreach ($t in $d.TablesOfContents) { $t.Update() }
    $d.Fields.Update() | Out-Null
    $d.Save()
    $d.ExportAsFixedFormat($Pdf, 17)
    Write-Output ("页数：" + $d.ComputeStatistics(2))
    $d.Close(0)
} finally {
    $word.Quit()
}
Write-Output ("已保存：" + $Docx)
Write-Output ("已导出：" + $Pdf)