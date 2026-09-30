# Excel 模板分析 PowerShell 脚本
Set-Location "税金底稿自动填报"

# 查找 Excel 文件
Write-Host "正在查找 Excel 模板文件..." -ForegroundColor Green
$excelFile = Get-ChildItem "文档\*.xlsx" | Select-Object -First 1

if ($null -eq $excelFile) {
    Write-Host "未找到 Excel 文件!" -ForegroundColor Red
    exit 1
}

Write-Host "找到文件：$($excelFile.FullName)" -ForegroundColor Green
Write-Host "文件大小：$($excelFile.Length) 字节" -ForegroundColor Green

# 复制到临时位置（无中文路径）
$tempPath = "D:\temp_tax_template.xlsx"
Write-Host "复制到临时位置：$tempPath" -ForegroundColor Green
Copy-Item $excelFile.FullName $tempPath -Force

# 使用 Python 分析
Write-Host "`n开始分析模板..." -ForegroundColor Green
python -c "
from openpyxl import load_workbook
import json

print('加载工作簿...')
wb = load_workbook('$tempPath', read_only=True, data_only=False)

print(f'工作表数量：{len(wb.sheetnames)}')
print(f'工作表列表:')

report = {
    'file': '$($excelFile.Name)',
    'sheets': [],
    'formulas': [],
    'cross_refs': []
}

for i, name in enumerate(wb.sheetnames, 1):
    sheet = wb[name]
    print(f'{i:2d}. {name}')
    
    sheet_info = {
        'index': i,
        'name': name,
        'rows': sheet.max_row,
        'cols': sheet.max_column,
        'formulas': []
    }
    
    # 分析前 50 行的公式
    formula_count = 0
    for row in range(1, min(51, sheet.max_row + 1)):
        for col in range(1, min(20, sheet.max_column + 1)):
            cell = sheet.cell(row=row, column=col)
            if cell.value and isinstance(cell.value, str) and cell.value.startswith('='):
                formula_info = {
                    'sheet': name,
                    'cell': cell.coordinate,
                    'formula': cell.value
                }
                sheet_info['formulas'].append(formula_info)
                report['formulas'].append(formula_info)
                formula_count += 1
                
                # 检查跨表引用
                if '!' in cell.value:
                    report['cross_refs'].append(formula_info)
    
    sheet_info['formula_count'] = formula_count
    report['sheets'].append(sheet_info)
    print(f'    公式数：{formula_count}')

# 保存报告
with open('文档/template_analysis.json', 'w', encoding='utf-8') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

print(f'\\n总公式数：{len(report[\"formulas\"])}')
print(f'跨表引用：{len(report[\"cross_refs\"])}')
print('报告已保存：文档/template_analysis.json')
"

# 清理临时文件
Remove-Item $tempPath -Force

Write-Host "`n分析完成!" -ForegroundColor Green
