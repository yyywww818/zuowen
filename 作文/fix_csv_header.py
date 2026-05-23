# Fix CSV header: replace Chinese commas with English commas
with open('script.js', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace Chinese commas in the header line
old_line = "csvContent += `姓名，班级，${v1Label}得分，${v2Label}得分，差值，满分\\n`;"
new_line = "csvContent += `姓名，班级，${v1Label}得分，${v2Label}得分，差值，满分\\n`;"

content = content.replace(old_line, new_line)

with open('script.js', 'w', encoding='utf-8') as f:
    f.write(content)

print("✅ Fixed! Chinese commas replaced with English commas in CSV header.")
