// 全局变量
let currentPaperData = null;
let currentStudents = [];
let currentStudentIndex = 0;
let allImageUrls = [];
let currentPage = 0;
const imagesPerPage = 2;
let sortColumn = null;
let sortReverse = false;
let selectedHistoryId = null;

// ==================== 标签页切换 ====================

function switchTab(tabName) {
    // 更新按钮状态
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    event.target.classList.add('active');
    
    // 更新内容显示
    document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
    document.getElementById(tabName + 'Tab').classList.add('active');
    
    // 如果切换到历史记录标签页，加载数据
    if (tabName === 'history') {
        loadHistoryList();
    }
}

// ==================== 工具函数 ====================

function showStatus(message, type = 'info') {
    const statusText = document.getElementById('statusText');
    statusText.textContent = message;
    statusText.style.color = type === 'error' ? '#f44336' : type === 'success' ? '#4caf50' : '#667eea';
}

function showProgress(show) {
    const progressBar = document.getElementById('progressBar');
    progressBar.style.display = show ? 'block' : 'none';
    if (show) {
        progressBar.classList.add('active');
    } else {
        progressBar.classList.remove('active');
    }
}

function showMessage(message, type = 'info') {
    if (type === 'error') {
        alert('❌ ' + message);
    } else if (type === 'success') {
        alert('✅ ' + message);
    } else {
        alert('ℹ️ ' + message);
    }
}

function confirmAction(message) {
    return confirm('⚠️ ' + message);
}

// ==================== API配置 ====================

function getConfig() {
    const userIdElement = document.getElementById('userId');
    const tokenElement = document.getElementById('token');
    
    return {
        card_id: document.getElementById('cardId').value,
        school_id: document.getElementById('schoolId').value,
        subject_id: document.getElementById('subjectId').value,
        // 如果输入框被隐藏（null），则使用预设的默认值
        user_id: userIdElement ? userIdElement.value : '11049886',
        token: tokenElement ? tokenElement.value : 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoiMTEwNDk4ODYiLCJ1c2VyX3R5cGUiOiIxMDAiLCJwbGF0Zm9ybSI6IjEiLCJleHAiOjE3NDQ2MjY0MDB9.YjVhNzQ2ZjctNjY5My00YjMwLWE2MjQtMDY1MTk0YmZmZjM3'
    };
}

async function queryData() {
    const config = getConfig();
    
    if (!config.user_id || !config.token) {
        showMessage('请填写 User ID 和 Token', 'error');
        return;
    }
    
    showStatus('正在获取数据...');
    showProgress(true);
    
    try {
        const response = await fetch('/api/query', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(config)
        });
        
        const result = await response.json();
        
        if (result.success) {
            currentPaperData = result.data;
            displayPaperInfo(result.data);
            displayStudentList(result.data);
            
            const count = result.data.count || (result.data.list ? result.data.list.length : 0);
            showStatus(`成功获取 ${count} 条记录`, 'success');
            
            // 启用保存按钮
            document.getElementById('saveDbBtn').disabled = false;
        } else {
            showStatus(result.message, 'error');
            showMessage(result.message, 'error');
        }
    } catch (error) {
        showStatus('请求失败: ' + error.message, 'error');
        showMessage('请求失败: ' + error.message, 'error');
    } finally {
        showProgress(false);
    }
}

async function saveConfig() {
    const config = getConfig();
    
    try {
        const response = await fetch('/api/config/save', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(config)
        });
        
        const result = await response.json();
        if (result.success) {
            showMessage('配置已保存', 'success');
        }
    } catch (error) {
        showMessage('保存失败: ' + error.message, 'error');
    }
}

async function loadConfig() {
    try {
        const response = await fetch('/api/config/load');
        const result = await response.json();
        
        if (result.success) {
            const config = result.data;
            document.getElementById('cardId').value = config.card_id || '';
            document.getElementById('schoolId').value = config.school_id || '';
            document.getElementById('subjectId').value = config.subject_id || '';
            
            // 安全设置：只有元素存在时才赋值
            if (document.getElementById('userId')) {
                document.getElementById('userId').value = config.user_id || '';
            }
            if (document.getElementById('token')) {
                document.getElementById('token').value = config.token || '';
            }
            showMessage('配置已加载', 'success');
        }
    } catch (error) {
        showMessage('加载失败: ' + error.message, 'error');
    }
}

// ==================== 数据展示 ====================

function displayPaperInfo(data) {
    const paperInfoCard = document.getElementById('paperInfoCard');
    
    // 统计学生数并提取 scan_task_id
    const studentsDict = {};
    const scanTasks = data.list[0].scan_task_list || [];
    let scanTaskId = 'N/A';
    
    for (const task of scanTasks) {
        if (task.scan_task_id) scanTaskId = task.scan_task_id;
        for (const student of task.student_detail_list || []) {
            const studentId = student.student_id;
            if (studentId && !studentsDict[studentId]) {
                studentsDict[studentId] = student;
            }
        }
    }
    
    const actualStudentCount = Object.keys(studentsDict).length;
    const paper = data.list[0];
    
    // 填充基础信息
    document.getElementById('infoCardId').textContent = paper.card_id || 'N/A';
    document.getElementById('infoTitle').textContent = paper.title || 'N/A';
    document.getElementById('infoSchoolId').textContent = paper.school_id || 'N/A';
    document.getElementById('infoSubjectId').textContent = paper.subject_id || 'N/A';
    document.getElementById('infoQuestionId').textContent = paper.question_id || 'N/A';
    document.getElementById('infoScanTasks').textContent = scanTasks.length;
    document.getElementById('infoStudents').textContent = actualStudentCount;
    document.getElementById('infoScanTaskId').textContent = scanTaskId;
    
    // 处理题目详情
    const detailSection = document.getElementById('infoQuestionDetail');
    if (paper.question_detail) {
        const qd = paper.question_detail;
        document.getElementById('infoQType').textContent = qd.question_type || 'N/A';
        document.getElementById('infoQCategory').textContent = qd.category_name || 'N/A';
        document.getElementById('infoQGrade').textContent = qd.grade || 'N/A';
        
        let score = qd.score || 0;
        if (!score || score === 0 && Object.keys(studentsDict).length > 0) {
            const firstStudent = Object.values(studentsDict)[0];
            score = firstStudent.src_score || 0;
        }
        document.getElementById('infoQScore').textContent = score;
        
        detailSection.style.display = 'block';
        
        // 处理题目要求
        const contentBox = document.getElementById('infoQContent');
        if (qd.content) {
            const cleanContent = qd.content.replace(/<[^>]+>/g, '');
            if (cleanContent) {
                document.getElementById('infoQContentText').textContent = cleanContent;
                contentBox.style.display = 'block';
            } else {
                contentBox.style.display = 'none';
            }
        } else {
            contentBox.style.display = 'none';
        }
        
        // 处理评分标准
        const ideaBox = document.getElementById('infoQIdea');
        if (qd.idea) {
            const cleanIdea = qd.idea.replace(/<[^>]+>/g, '');
            if (cleanIdea) {
                document.getElementById('infoQIdeaText').textContent = cleanIdea;
                ideaBox.style.display = 'block';
            } else {
                ideaBox.style.display = 'none';
            }
        } else {
            ideaBox.style.display = 'none';
        }
    } else {
        detailSection.style.display = 'none';
    }
    
    paperInfoCard.style.display = 'block';
}

function displayStudentList(data) {
    const tbody = document.getElementById('studentTableBody');
    tbody.innerHTML = '';
    
    const studentsDict = {};
    const paper = data.list[0];
    const scanTasks = paper.scan_task_list || [];
    
    for (const task of scanTasks) {
        for (const student of task.student_detail_list || []) {
            const studentId = student.student_id;
            if (studentId && !studentsDict[studentId]) {
                studentsDict[studentId] = student;
            }
        }
    }
    
    currentStudents = Object.values(studentsDict);
    
    if (currentStudents.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="empty">暂无学生数据</td></tr>';
        return;
    }
    
    currentStudents.forEach((student, index) => {
        const score = student.score || 0;
        const srcScore = student.src_score || 0;
        const scoreRate = srcScore > 0 ? ((score / srcScore) * 100).toFixed(1) + '%' : '0%';
        
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${student.student_name || 'N/A'}</td>
            <td>${student.class_name || 'N/A'}</td>
            <td>${score}</td>
            <td>${srcScore}</td>
            <td>${scoreRate}</td>
        `;
        row.addEventListener('click', () => selectStudent(index));
        tbody.appendChild(row);
    });
    
    // 自动选择第一个学生
    if (currentStudents.length > 0) {
        selectStudent(0);
    }
}

function selectStudent(index) {
    currentStudentIndex = index;
    const student = currentStudents[index];
    
    // 更新表格选中状态
    const rows = document.querySelectorAll('#studentTableBody tr');
    rows.forEach((row, i) => {
        if (i === index) {
            row.classList.add('selected');
        } else {
            row.classList.remove('selected');
        }
    });
    
    // 加载图片
    loadStudentImages(student);
}

function loadStudentImages(student) {
    const answerUrls = student.answer_url || [];
    allImageUrls = [];
    
    for (const answerGroup of answerUrls) {
        const urls = answerGroup.urls || [];
        allImageUrls.push(...urls);
    }
    
    if (allImageUrls.length === 0) {
        clearImages();
        return;
    }
    
    currentPage = 0;
    displayPage(0);
}

function displayPage(pageIndex) {
    const totalPages = Math.ceil(allImageUrls.length / imagesPerPage);
    
    if (pageIndex < 0 || pageIndex >= totalPages) return;
    
    currentPage = pageIndex;
    
    // 更新页码标签
    document.getElementById('pageLabel').textContent = `第 ${pageIndex + 1}/${totalPages} 页`;
    
    // 更新按钮状态
    document.getElementById('prevBtn').disabled = pageIndex === 0;
    document.getElementById('nextBtn').disabled = pageIndex >= totalPages - 1;
    
    // 计算当前页的图片索引
    const startIdx = pageIndex * imagesPerPage;
    
    // 显示第1张图片
    if (startIdx < allImageUrls.length) {
        loadImageToCanvas(allImageUrls[startIdx], 'canvas1');
    } else {
        clearCanvas('canvas1');
    }
    
    // 显示第2张图片
    if (startIdx + 1 < allImageUrls.length) {
        loadImageToCanvas(allImageUrls[startIdx + 1], 'canvas2');
    } else {
        clearCanvas('canvas2', '无更多图片');
    }
}

function loadImageToCanvas(url, canvasId) {
    const canvas = document.getElementById(canvasId);
    const ctx = canvas.getContext('2d');
    
    const img = new Image();
    img.crossOrigin = 'anonymous';
    
    img.onload = function() {
        // 调整画布大小
        const container = canvas.parentElement;
        const maxWidth = container.clientWidth - 20;
        const maxHeight = container.clientHeight - 20;
        
        let width = img.width;
        let height = img.height;
        
        const ratio = Math.min(maxWidth / width, maxHeight / height);
        width *= ratio;
        height *= ratio;
        
        canvas.width = width;
        canvas.height = height;
        
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.drawImage(img, 0, 0, width, height);
    };
    
    img.onerror = function() {
        clearCanvas(canvasId, '加载失败');
    };
    
    img.src = url;
}

function clearCanvas(canvasId, message = '') {
    const canvas = document.getElementById(canvasId);
    const ctx = canvas.getContext('2d');
    
    const container = canvas.parentElement;
    canvas.width = container.clientWidth - 20;
    canvas.height = container.clientHeight - 20;
    
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    
    if (message) {
        ctx.fillStyle = '#999';
        ctx.font = '14px Arial';
        ctx.textAlign = 'center';
        ctx.fillText(message, canvas.width / 2, canvas.height / 2);
    }
}

function clearImages() {
    clearCanvas('canvas1');
    clearCanvas('canvas2');
    document.getElementById('pageLabel').textContent = '第 0/0 页';
    document.getElementById('prevBtn').disabled = true;
    document.getElementById('nextBtn').disabled = true;
}

function prevPage() {
    if (currentPage > 0) {
        displayPage(currentPage - 1);
    }
}

function nextPage() {
    const totalPages = Math.ceil(allImageUrls.length / imagesPerPage);
    if (currentPage < totalPages - 1) {
        displayPage(currentPage + 1);
    }
}

// ==================== 表格排序 ====================

function sortTable(columnIndex) {
    if (sortColumn === columnIndex) {
        sortReverse = !sortReverse;
    } else {
        sortColumn = columnIndex;
        sortReverse = false;
    }
    
    const tbody = document.getElementById('studentTableBody');
    const rows = Array.from(tbody.querySelectorAll('tr'));
    
    rows.sort((a, b) => {
        const aText = a.cells[columnIndex].textContent;
        const bText = b.cells[columnIndex].textContent;
        
        let aVal, bVal;
        if (columnIndex === 2 || columnIndex === 3) {
            // 得分、满分 - 数值排序
            aVal = parseFloat(aText) || 0;
            bVal = parseFloat(bText) || 0;
        } else if (columnIndex === 4) {
            // 得分率 - 百分比排序
            aVal = parseFloat(aText.replace('%', '')) || 0;
            bVal = parseFloat(bText.replace('%', '')) || 0;
        } else {
            // 字符串排序
            aVal = aText;
            bVal = bText;
        }
        
        if (aVal < bVal) return sortReverse ? 1 : -1;
        if (aVal > bVal) return sortReverse ? -1 : 1;
        return 0;
    });
    
    rows.forEach(row => tbody.appendChild(row));
}

// ==================== 保存到数据库 ====================

async function saveToDatabase() {
    const testName = document.getElementById('testName').value.trim();
    const versionLabel = document.getElementById('versionLabel').value.trim() || '1.0';
    
    if (!testName) {
        showMessage('请填写测试名称', 'error');
        return;
    }
    
    if (!currentPaperData || !currentPaperData.list || currentPaperData.list.length === 0) {
        showMessage('没有可保存的数据', 'error');
        return;
    }
    
    const paper = currentPaperData.list[0];
    const studentCount = currentStudents.length;
    
    if (!confirmAction(`确定要保存测试 "${testName}" 吗？\n试卷: ${paper.title || 'N/A'}\n版本: ${versionLabel}\n学生数: ${studentCount}`)) {
        return;
    }
    
    showStatus('正在保存到数据库...');
    showProgress(true);
    
    try {
        const response = await fetch('/api/save', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                test_name: testName,
                version_label: versionLabel,
                paper_data: paper
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            showStatus(`✅ 已保存: ${testName} (${studentCount}名学生)`, 'success');
            showMessage(`数据已成功保存到数据库！

测试名称: ${testName}
版本: ${versionLabel}
学生数量: ${studentCount}`, 'success');
            document.getElementById('testName').value = '';
        } else {
            showStatus(result.message, 'error');
            showMessage(result.message, 'error');
        }
    } catch (error) {
        showStatus('保存失败: ' + error.message, 'error');
        showMessage('保存失败: ' + error.message, 'error');
    } finally {
        showProgress(false);
    }
}

// ==================== 历史记录 ====================

async function loadHistoryList() {
    try {
        const response = await fetch('/api/history/list');
        const result = await response.json();
        
        if (result.success) {
            displayHistoryList(result.data);
        }
    } catch (error) {
        console.error('加载历史记录失败:', error);
    }
}

function displayHistoryList(records) {
    const tbody = document.getElementById('historyTableBody');
    const countSpan = document.getElementById('recordCount');
    tbody.innerHTML = '';
    
    // 更新记录数
    if (countSpan) countSpan.textContent = `${records.length} 条记录`;
    
    if (records.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="empty">暂无记录</td></tr>';
        return;
    }
    
    records.forEach(record => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td class="col-checkbox"><input type="checkbox" class="history-checkbox" value="${record.id}"></td>
            <td><span class="version-badge">${record.version_label || 'N/A'}</span></td>
            <td class="col-test-name" title="${record.test_name}">${record.test_name}</td>
            <td class="col-paper-name" title="${record.paper_title}">${record.paper_title}</td>
            <td class="col-count">${record.student_count}</td>
        `;
        row.addEventListener('click', (e) => {
            if (e.target.type !== 'checkbox') {
                selectHistoryRecord(record.id, row);
            }
        });
        tbody.appendChild(row);
    });
}

async function selectHistoryRecord(runId, row) {
    selectedHistoryId = runId;
    
    // 更新选中状态
    document.querySelectorAll('#historyTableBody tr').forEach(r => r.classList.remove('selected'));
    row.classList.add('selected');
    
    // 加载详情
    try {
        const response = await fetch(`/api/history/detail/${runId}`);
        const result = await response.json();
        
        if (result.success) {
            displayStudentDetails(result.data);
        }
    } catch (error) {
        console.error('加载详情失败:', error);
    }
}

function displayStudentDetails(students) {
    const tbody = document.getElementById('detailTableBody');
    tbody.innerHTML = '';
    
    if (students.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="empty">暂无数据</td></tr>';
        return;
    }
    
    students.forEach(student => {
        const scoreRate = student.score_rate ? student.score_rate.toFixed(1) + '%' : '0%';
        
        // 生成图片链接
        let imageLinksHtml = '';
        if (student.image_urls && student.image_urls.length > 0) {
            imageLinksHtml = student.image_urls.map((url) => 
                `<a href="${url}" target="_blank" class="image-link" title="${url}">${url}</a>`
            ).join('<br>');
        } else {
            imageLinksHtml = '<span class="no-image">无</span>';
        }
        
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${student.student_name || 'N/A'}</td>
            <td>${student.class_name || 'N/A'}</td>
            <td>${student.score}</td>
            <td>${student.src_score}</td>
            <td>${scoreRate}</td>
            <td class="image-links-cell">${imageLinksHtml}</td>
        `;
        tbody.appendChild(row);
    });
}

async function exportHistory() {
    if (!selectedHistoryId) {
        showMessage('请先选择一条测试记录', 'error');
        return;
    }
    
    window.open(`/api/history/export/${selectedHistoryId}`, '_blank');
}

async function deleteHistory() {
    if (!selectedHistoryId) {
        showMessage('请先选择一条测试记录', 'error');
        return;
    }
    
    if (!confirmAction('确定要删除这条测试记录吗？\n该操作不可恢复！')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/history/delete/${selectedHistoryId}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showMessage('删除成功', 'success');
            loadHistoryList();
            document.getElementById('detailTableBody').innerHTML = '<tr><td colspan="5" class="empty">请选择测试记录</td></tr>';
            selectedHistoryId = null;
        } else {
            showMessage(result.message, 'error');
        }
    } catch (error) {
        showMessage('删除失败: ' + error.message, 'error');
    }
}

function exportCompareResult() {
    // 获取对比信息
    const v1Label = document.getElementById('colVersion1').textContent.replace('得分', '').trim() || '版本 1';
    const v2Label = document.getElementById('colVersion2').textContent.replace('得分', '').trim() || '版本 2';
    
    // 获取表格数据
    const rows = document.querySelectorAll('#compareTableBody tr');
    
    // 构建 CSV 内容
    let csvContent = "\uFEFF"; // UTF-8 BOM
    csvContent += `对比结果导出：${v1Label} vs ${v2Label}\n\n`;
    csvContent += `姓名，班级，${v1Label}得分，${v2Label}得分，差值，满分\n`;
    
    rows.forEach(row => {
        const cells = row.querySelectorAll('td');
        if (cells.length > 0) {
            const name = cells[0]?.textContent || '';
            const cls = cells[1]?.textContent || '';
            const score1 = cells[2]?.textContent || '';
            const score2 = cells[3]?.textContent || '';
            const diff = cells[4]?.textContent || '';
            const maxScore = cells[5]?.textContent || '';
            
            csvContent += `${name},${cls},${score1},${score2},${diff},${maxScore}\n`;
        }
    });
    
    // 创建下载链接
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    const url = URL.createObjectURL(blob);
    link.setAttribute('href', url);
    link.setAttribute('download', `版本对比结果_${v1Label}_vs_${v2Label}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

// ==================== 版本对比功能 ====================

function toggleSelectAll(checkbox) {
    const checkboxes = document.querySelectorAll('.history-checkbox');
    checkboxes.forEach(cb => cb.checked = checkbox.checked);
}

async function compareSelected() {
    const checkboxes = document.querySelectorAll('.history-checkbox:checked');
    
    if (checkboxes.length !== 2) {
        showMessage('请勾选恰好两条记录进行对比', 'error');
        return;
    }
    
    const runId1 = checkboxes[0].value;
    const runId2 = checkboxes[1].value;
    
    showStatus('正在加载对比数据...');
    showProgress(true);
    
    try {
        const response = await fetch('/api/history/compare', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                run_id_1: parseInt(runId1),
                run_id_2: parseInt(runId2)
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            displayCompareResult(result.data);
            document.getElementById('compareModal').style.display = 'flex';
        } else {
            showMessage(result.message, 'error');
        }
    } catch (error) {
        showMessage('对比失败: ' + error.message, 'error');
    } finally {
        showProgress(false);
    }
}

function displayCompareResult(data) {
    const compareInfo = document.getElementById('compareInfo');
    const v1 = data.version1;
    const v2 = data.version2;
    
    compareInfo.innerHTML = `
        <div class="compare-version">
            <h4>📘 ${v1.version_label || '版本1'}</h4>
            <p><strong>测试名称:</strong> ${v1.test_name}</p>
            <p><strong>Scan Task ID:</strong> ${v1.scan_task_id}</p>
        </div>
        <div class="compare-version">
            <h4>📗 ${v2.version_label || '版本2'}</h4>
            <p><strong>测试名称:</strong> ${v2.test_name}</p>
            <p><strong>Scan Task ID:</strong> ${v2.scan_task_id}</p>
        </div>
    `;
    
    // 更新表头
    document.getElementById('colVersion1').textContent = `${v1.version_label || '版本1'}得分`;
    document.getElementById('colVersion2').textContent = `${v2.version_label || '版本2'}得分`;
    
    // 渲染表格
    const tbody = document.getElementById('compareTableBody');
    tbody.innerHTML = '';
    
    if (data.students.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="empty">暂无对比数据</td></tr>';
        return;
    }
    
    data.students.forEach(student => {
        const diff = student.diff;
        let diffClass = 'diff-zero';
        let diffText = diff.toFixed(1);
        
        if (diff > 0) {
            diffClass = 'diff-positive';
            diffText = '+' + diffText;
        } else if (diff < 0) {
            diffClass = 'diff-negative';
        }
        
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${student.student_name}</td>
            <td>${student.class_name}</td>
            <td>${student.score1}</td>
            <td>${student.score2}</td>
            <td class="${diffClass}">${diffText}</td>
            <td>${student.src_score}</td>
        `;
        tbody.appendChild(row);
    });
}

function closeCompareModal() {
    document.getElementById('compareModal').style.display = 'none';
}
