param(
    [Parameter(Mandatory=$true)][string]$DocxPath,
    [Parameter(Mandatory=$true)][string]$PdfPath,
    [Parameter(Mandatory=$true)][string]$PagesDir
)

$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path $PagesDir | Out-Null

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($DocxPath, $false, $true)
    $doc.SaveAs2([ref]$PdfPath, [ref]17) # 17 = wdFormatPDF
    $doc.Close($false)
} finally {
    $word.Quit()
    [System.Runtime.Interopservices.Marshal]::ReleaseComObject($word) | Out-Null
}

python -c "
import fitz, os
pdf_path = r'$PdfPath'
out_dir = r'$PagesDir'
doc = fitz.open(pdf_path)
print(f'PDF TOTAL PAGES: {len(doc)}')
for i, page in enumerate(doc):
    pix = page.get_pixmap(dpi=150)
    out = os.path.join(out_dir, f'page_{i+1:02d}.png')
    pix.save(out)
    print(f'Rendered {out}')
# Also run forensic text scan on PDF
full_text = '\n'.join(p.get_text() for p in doc)
print('Em-dash count in PDF:', full_text.count('\u2014'))
print('Stray double-asterisk count in PDF:', full_text.count('**'))
print('Stray markup brace {{ / }} count in PDF:', full_text.count('{{'), '/', full_text.count('}}'))
print('Exclamation mark count in PDF:', full_text.count('!'))
print('Total words in PDF:', len(full_text.split()))
"
