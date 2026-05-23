/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState, useEffect, useRef } from 'react';
import { 
  Search, 
  Filter, 
  User, 
  Home, 
  FileText, 
  Monitor, 
  Edit3, 
  Users, 
  BookOpen, 
  TrendingUp, 
  Eye, 
  PlusCircle, 
  Settings,
  Play,
  Code,
  Terminal,
  Sparkles,
  CheckCircle2,
  AlertCircle,
  MousePointer2,
  ChevronDown,
  MoreHorizontal,
  Download,
  ClipboardCheck,
  MessageSquare,
  History
} from 'lucide-react';
import { motion, AnimatePresence } from 'motion/react';
import { MOCK_ASSIGNMENTS, SIDEBAR_ITEMS, Assignment } from './constants';
import { GoogleGenAI, Type } from "@google/genai";
import Markdown from 'react-markdown';
import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

const ICON_MAP: Record<string, any> = {
  Home, FileText, Monitor, Edit3, Users, BookOpen, TrendingUp, Eye
};

// --- AI Service ---
const getAI = () => new GoogleGenAI({ apiKey: process.env.GEMINI_API_KEY });

const generateTestScript = async (prompt: string) => {
  try {
    const ai = getAI();
    const response = await ai.models.generateContent({
      model: "gemini-3-flash-preview",
      contents: `You are a QA Automation Engineer. Write a Playwright test script in TypeScript for the following request: "${prompt}". 
      The target UI is an educational platform with a sidebar, a search bar, and assignment cards.
      Return ONLY the code block.`,
    });
    return response.text || "";
  } catch (error) {
    console.error("AI Script Generation failed:", error);
    return "// Error generating script. Please try again.";
  }
};

const suggestTestCases = async () => {
  try {
    const ai = getAI();
    const response = await ai.models.generateContent({
      model: "gemini-3-flash-preview",
      contents: `Analyze the following UI components of a school management system and suggest 5 critical automated test cases:
      - Sidebar navigation
      - Assignment list with status (submitted/total)
      - Search and Filter functionality
      - Action buttons: Grading, Reports, Download.
      Return as a Markdown list.`,
    });
    return response.text || "";
  } catch (error) {
    return "Unable to fetch suggestions.";
  }
};

// --- Components ---

const SidebarItem = ({ icon: IconName, label, active = false }: { icon: string, label: string, active?: boolean }) => {
  const Icon = ICON_MAP[IconName] || Home;
  return (
    <div className={cn(
      "flex flex-col items-center gap-1 py-3 cursor-pointer transition-colors w-full",
      active ? "text-blue-600 bg-blue-50 border-r-4 border-blue-600" : "text-gray-500 hover:bg-gray-50"
    )}>
      <Icon className="w-5 h-5" />
      <span className="text-[10px] font-medium">{label}</span>
    </div>
  );
};

const AssignmentCard = ({ data, isHighlighted }: { data: Assignment, isHighlighted?: boolean }) => {
  return (
    <motion.div 
      animate={isHighlighted ? { scale: 1.02, borderColor: '#2563eb', boxShadow: '0 0 0 2px rgba(37, 99, 235, 0.2)' } : { scale: 1, borderColor: '#f3f4f6' }}
      className="bg-white border rounded-lg p-5 shadow-sm mb-4 relative overflow-hidden"
    >
      <div className="flex justify-between items-start mb-4">
        <div className="flex items-center gap-2">
          <span className={cn(
            "text-[10px] px-2 py-0.5 rounded font-bold",
            data.type === '扫描' ? "bg-green-100 text-green-600" : "bg-orange-100 text-orange-600"
          )}>
            {data.type}
          </span>
          <span className="bg-gray-100 text-gray-600 text-[10px] px-2 py-0.5 rounded font-bold">{data.subject}</span>
          <span className="bg-gray-100 text-gray-600 text-[10px] px-2 py-0.5 rounded font-bold">{data.method}</span>
          <span className="text-gray-400 text-[10px] ml-2">{data.publishTime}</span>
        </div>
        <div className="flex items-center gap-4 text-xs font-medium">
          <button className="text-red-500 hover:underline">作业核查</button>
          <button className="text-gray-400 flex items-center gap-1 hover:text-blue-600">
            <Download className="w-3 h-3" /> 下载
          </button>
          <button className="text-gray-400 flex items-center gap-1 hover:text-blue-600">
            更多 <ChevronDown className="w-3 h-3" />
          </button>
        </div>
      </div>

      <h3 className="text-base font-bold text-gray-800 mb-4">{data.title}</h3>

      <div className="flex justify-between items-center bg-gray-50 p-3 rounded-md">
        <div className="flex items-center gap-8 text-xs text-gray-600">
          <span className="font-bold text-gray-400">{data.className}</span>
          <span>{data.submissionCount}</span>
          <span className="text-blue-600 font-medium">{data.averageScore}</span>
        </div>
        <div className="flex items-center gap-4 text-xs font-medium text-gray-400">
          <button className="flex items-center gap-1 hover:text-blue-600"><Edit3 className="w-3 h-3" /> 去批改</button>
          <button className="flex items-center gap-1 hover:text-blue-600"><MessageSquare className="w-3 h-3" /> 去讲评</button>
          <button className="flex items-center gap-1 hover:text-blue-600"><History className="w-3 h-3" /> 看报告</button>
        </div>
      </div>
    </motion.div>
  );
};

export default function App() {
  const [script, setScript] = useState<string>(`// Playwright Test Script
test('Verify Assignment List', async ({ page }) => {
  await page.goto('/home');
  await expect(page.locator('text=第八单元综合检测卷')).toBeVisible();
  await page.click('text=去批改');
});`);
  const [logs, setLogs] = useState<string[]>([]);
  const [isRunning, setIsRunning] = useState(false);
  const [highlightedElement, setHighlightedElement] = useState<string | null>(null);
  const [aiPrompt, setAiPrompt] = useState("");
  const [suggestions, setSuggestions] = useState<string>("");
  const [isGenerating, setIsGenerating] = useState(false);

  useEffect(() => {
    suggestTestCases().then(setSuggestions);
  }, []);

  const runTest = async () => {
    setIsRunning(true);
    setLogs(["[INFO] Starting test execution...", "[INFO] Navigating to /home..."]);
    
    // Simple simulation of test steps
    await new Promise(r => setTimeout(r, 1000));
    setLogs(prev => [...prev, "[STEP] Finding assignment card: '第八单元综合检测卷'..."]);
    setHighlightedElement('1');
    
    await new Promise(r => setTimeout(r, 1500));
    setLogs(prev => [...prev, "[STEP] Clicking '去批改' button..."]);
    
    await new Promise(r => setTimeout(r, 1000));
    setLogs(prev => [...prev, "[SUCCESS] Test completed successfully in 3.5s"]);
    setIsRunning(false);
    setHighlightedElement(null);
  };

  const handleGenerate = async () => {
    if (!aiPrompt) return;
    setIsGenerating(true);
    const newScript = await generateTestScript(aiPrompt);
    setScript(newScript);
    setIsGenerating(false);
  };

  return (
    <div className="h-screen flex flex-col bg-gray-100 overflow-hidden font-sans">
      {/* Top Header */}
      <header className="bg-white border-b px-6 py-3 flex justify-between items-center z-10">
        <div className="flex items-center gap-3">
          <div className="bg-blue-600 p-2 rounded-lg">
            <Code className="text-white w-5 h-5" />
          </div>
          <h1 className="font-bold text-lg text-gray-800 tracking-tight">QA Automation Studio</h1>
        </div>
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2 bg-gray-50 px-3 py-1.5 rounded-full border border-gray-200">
            <Sparkles className="w-4 h-4 text-amber-500" />
            <span className="text-xs font-bold text-gray-600 uppercase tracking-wider">AI Powered</span>
          </div>
          <button className="p-2 text-gray-400 hover:text-gray-600"><Settings className="w-5 h-5" /></button>
          <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center text-blue-600">
            <User className="w-5 h-5" />
          </div>
        </div>
      </header>

      <div className="flex-1 flex overflow-hidden">
        {/* Left Panel: Script Editor & AI */}
        <div className="w-1/3 border-r bg-white flex flex-col">
          <div className="p-4 border-b flex justify-between items-center bg-gray-50/50">
            <div className="flex items-center gap-2">
              <Terminal className="w-4 h-4 text-gray-400" />
              <span className="text-xs font-bold uppercase tracking-widest text-gray-400">Test Script</span>
            </div>
            <button 
              onClick={runTest}
              disabled={isRunning}
              className={cn(
                "flex items-center gap-2 px-4 py-1.5 rounded-md font-bold text-sm transition-all",
                isRunning ? "bg-gray-100 text-gray-400" : "bg-blue-600 text-white hover:bg-blue-700 shadow-md shadow-blue-100"
              )}
            >
              {isRunning ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4 fill-current" />}
              {isRunning ? "Running..." : "Run Test"}
            </button>
          </div>

          <div className="flex-1 p-4 font-mono text-sm">
            <textarea 
              value={script}
              onChange={(e) => setScript(e.target.value)}
              className="w-full h-full bg-gray-900 text-green-400 p-4 rounded-lg resize-none outline-none focus:ring-2 focus:ring-blue-500/50"
              spellCheck={false}
            />
          </div>

          <div className="p-4 border-t bg-gray-50">
            <div className="flex items-center gap-2 mb-3">
              <Sparkles className="w-4 h-4 text-blue-600" />
              <span className="text-xs font-bold text-gray-700">AI Assistant</span>
            </div>
            <div className="flex gap-2">
              <input 
                type="text" 
                placeholder="Describe a test case..."
                value={aiPrompt}
                onChange={(e) => setAiPrompt(e.target.value)}
                className="flex-1 bg-white border rounded-md px-3 py-2 text-sm outline-none focus:border-blue-500"
              />
              <button 
                onClick={handleGenerate}
                disabled={isGenerating}
                className="bg-gray-800 text-white px-4 py-2 rounded-md text-sm font-bold hover:bg-black transition-colors disabled:opacity-50"
              >
                {isGenerating ? "..." : "Generate"}
              </button>
            </div>
            <div className="mt-4 max-h-40 overflow-y-auto text-[11px] text-gray-500 bg-white p-3 rounded border border-dashed border-gray-300">
              <p className="font-bold mb-1 text-gray-700">Suggested Scenarios:</p>
              <Markdown>{suggestions}</Markdown>
            </div>
          </div>
        </div>

        {/* Right Panel: Target UI Mock */}
        <div className="flex-1 flex flex-col bg-[#f0f2f5] relative">
          {/* Mock Browser Header */}
          <div className="bg-white border-b px-6 py-2 flex items-center justify-between shadow-sm">
            <div className="flex items-center gap-4 flex-1">
              <div className="flex items-center gap-2 bg-gray-100 px-4 py-1.5 rounded-md flex-1 max-w-md border">
                <Search className="w-4 h-4 text-gray-400" />
                <input type="text" placeholder="搜索" className="bg-transparent outline-none text-sm w-full" />
              </div>
              <button className="flex items-center gap-2 text-gray-500 text-sm hover:text-blue-600">
                <Filter className="w-4 h-4" /> 筛选
              </button>
            </div>
            <div className="flex items-center gap-4">
              <div className="text-right">
                <div className="text-xs font-bold text-gray-800 flex items-center gap-1">
                  蔚老师 <ChevronDown className="w-3 h-3" />
                </div>
                <div className="text-[10px] text-gray-400">学校管理员</div>
              </div>
              <div className="w-8 h-8 bg-gray-200 rounded-full"></div>
            </div>
          </div>

          <div className="flex-1 flex overflow-hidden">
            {/* Mock Sidebar */}
            <div className="w-20 bg-white border-r flex flex-col items-center py-4">
              <div className="w-10 h-10 bg-orange-50 rounded-xl flex items-center justify-center mb-6 shadow-sm">
                <span className="text-orange-600 font-black text-xl italic">A1</span>
              </div>
              <div className="text-[10px] text-gray-400 font-bold mb-4 text-center px-1">珠海高新区读书郎测试学校</div>
              <div className="bg-gray-100 rounded-md px-2 py-1 text-[10px] font-bold text-gray-500 mb-6 flex items-center gap-1">
                初中化学 <ChevronDown className="w-2 h-2" />
              </div>
              
              <div className="flex-1 w-full flex flex-col">
                {SIDEBAR_ITEMS.map(item => (
                  <SidebarItem key={item.label} {...item} />
                ))}
              </div>

              <div className="mt-auto flex flex-col items-center gap-4 pb-4">
                <div className="flex flex-col items-center gap-1 text-gray-400">
                  <PlusCircle className="w-6 h-6" />
                  <span className="text-[10px]">发布</span>
                </div>
                <div className="flex flex-col items-center gap-1 text-gray-400">
                  <Settings className="w-6 h-6" />
                  <span className="text-[10px]">管理</span>
                </div>
              </div>
            </div>

            {/* Mock Content Area */}
            <div className="flex-1 overflow-y-auto p-8">
              <div className="max-w-4xl mx-auto">
                {MOCK_ASSIGNMENTS.map(item => (
                  <AssignmentCard 
                    key={item.id} 
                    data={item} 
                    isHighlighted={highlightedElement === item.id}
                  />
                ))}
              </div>
            </div>
          </div>

          {/* Floating Console */}
          <div className="absolute bottom-6 right-6 w-80 bg-gray-900 rounded-xl shadow-2xl border border-gray-700 overflow-hidden">
            <div className="bg-gray-800 px-4 py-2 flex justify-between items-center">
              <div className="flex items-center gap-2">
                <div className="w-2 h-2 rounded-full bg-green-500"></div>
                <span className="text-[10px] font-bold text-gray-300 uppercase tracking-widest">Execution Log</span>
              </div>
              <button onClick={() => setLogs([])} className="text-[10px] text-gray-500 hover:text-white">Clear</button>
            </div>
            <div className="p-4 h-40 overflow-y-auto font-mono text-[10px] space-y-1">
              {logs.length === 0 && <p className="text-gray-600 italic">No logs to display...</p>}
              {logs.map((log, i) => (
                <div key={i} className={cn(
                  log.includes('[SUCCESS]') ? "text-green-400" : 
                  log.includes('[STEP]') ? "text-blue-400" : "text-gray-400"
                )}>
                  {log}
                </div>
              ))}
            </div>
          </div>

          {/* Cursor Simulation Overlay */}
          {isRunning && (
            <motion.div 
              initial={{ x: 0, y: 0 }}
              animate={{ x: 400, y: 300 }}
              transition={{ duration: 1, repeat: Infinity, repeatType: 'reverse' }}
              className="absolute pointer-events-none z-50"
            >
              <MousePointer2 className="w-6 h-6 text-blue-600 fill-current drop-shadow-md" />
            </motion.div>
          )}
        </div>
      </div>
    </div>
  );
}

const Loader2 = ({ className }: { className?: string }) => (
  <svg className={cn("animate-spin", className)} xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
  </svg>
);
