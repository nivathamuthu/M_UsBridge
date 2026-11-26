# export_pdf.ps1 - exports SharePoint_Proposal.docx to SharePoint_Proposal.pdf using Microsoft Word.
# Needs Word installed on this PC. Run from the project folder:
#   powershell -File part3_sharepoint\export_pdf.ps1
#
# Why it works this way: on this PC, starting Word invisibly through COM hung. Opening the file
# normally, then attaching to that running Word from a separate background job, worked. If your
# PC differs, just open the .docx in Word and use File > Export > PDF.

$folder = Split-Path -Parent $MyInvocation.MyCommand.Path
$docx = Join-Path $folder "SharePoint_Proposal.docx"
$pdf = Join-Path $folder "SharePoint_Proposal.pdf"
$wordExe = "C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE"

Get-Process WINWORD -ErrorAction SilentlyContinue | Stop-Process -Force   # start from a clean Word
Start-Sleep -Seconds 2
Start-Process $wordExe -ArgumentList "`"$docx`""
Start-Sleep -Seconds 15                                                    # let Word open the file

$job = Start-Job -ArgumentList $pdf {
    param($pdfPath)
    $word = [Runtime.InteropServices.Marshal]::GetActiveObject("Word.Application")
    $doc = $word.ActiveDocument
    $pages = $doc.ComputeStatistics(2)                                     # 2 = count pages
    $doc.SaveAs2($pdfPath, 17)                                             # 17 = PDF
    "Pages in Word: $pages"
}
if (Wait-Job $job -Timeout 90) {
    Receive-Job $job
    Write-Output "Wrote $pdf"
} else {
    Stop-Job $job
    Write-Output "Export timed out. Open the .docx in Word and use File > Export > PDF instead."
}
Get-Process WINWORD -ErrorAction SilentlyContinue | Stop-Process -Force   # close Word; the .docx is unchanged
