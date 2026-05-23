export interface Assignment {
  id: string;
  title: string;
  type: '扫描' | '平板';
  subject: string;
  method: string;
  publishTime: string;
  deadline?: string;
  className: string;
  submissionCount: string;
  averageScore: string;
}

export const MOCK_ASSIGNMENTS: Assignment[] = [
  {
    id: '1',
    title: '第八单元综合检测卷 (2026-02-03 10:43)',
    type: '扫描',
    subject: '化学',
    method: '全卷智批',
    publishTime: '2026-02-03 13:31 发布',
    className: '八年级1班',
    submissionCount: '7/17人提交',
    averageScore: '得分率: 80.2%'
  },
  {
    id: '2',
    title: '第五章 作业10 用化学沉淀法去除粗盐中的杂质离子 (2026-02-03 10:03)',
    type: '扫描',
    subject: '化学',
    method: '全卷智批',
    publishTime: '2026-02-03 10:36 发布',
    className: '八年级1班',
    submissionCount: '7/17人提交',
    averageScore: '得分率: 84.6%'
  },
  {
    id: '3',
    title: '2025-11-17化学限时练习',
    type: '平板',
    subject: '共11题, 0个资源',
    method: '平板测试',
    publishTime: '2025-11-17 16:54 发布',
    deadline: '2025-11-20 23:59 截止',
    className: '七年级1班',
    submissionCount: '1/5人提交',
    averageScore: '得分率: 68.2%'
  }
];

export const SIDEBAR_ITEMS = [
  { icon: 'Home', label: '首页', active: true },
  { icon: 'FileText', label: '资源' },
  { icon: 'Monitor', label: '课程' },
  { icon: 'Edit3', label: '错题' },
  { icon: 'Users', label: '课堂' },
  { icon: 'BookOpen', label: '阅卷' },
  { icon: 'TrendingUp', label: '提升' },
  { icon: 'Eye', label: '监督' },
];
