import React, { useState, useEffect } from 'react';
import axios from 'axios';

interface ResearchRequest {
  question: string;
  max_loops: number;
}

interface ResearchResponse {
  answer: string;
  sources: Array<any>;
}

interface TracingStep {
  step_name: string;
  input: any;
  output: any;
  event: string;
  status?: 'completed' | 'running' | 'pending';
}

function App() {
  const [question, setQuestion] = useState('');
  const [maxLoops, setMaxLoops] = useState(3);
  const [answer, setAnswer] = useState('');
  const [sources, setSources] = useState<Array<any>>([]);
  const [tracingData, setTracingData] = useState<TracingStep[]>([]);
  const [loading, setLoading] = useState(false);
  const [activeStep, setActiveStep] = useState(0);

  // 模拟研究步骤数据
  const [researchSteps, setResearchSteps] = useState<{
    step_name: string;
    status: 'completed' | 'running' | 'pending';
    description: string;
  }[]>([]);

  const handleResearch = async () => {
    setLoading(true);
    setAnswer('');
    setSources([]);
    setTracingData([]);
    setActiveStep(0);

    // 初始化研究步骤
    setResearchSteps([
      { step_name: 'Generating Search Queries', status: 'running', description: `${question}` },
      { step_name: 'Web Research', status: 'pending', description: 'Gathering sources...' },
      { step_name: 'Reflection', status: 'pending', description: 'Analyzing information...' },
      { step_name: 'Web Research', status: 'pending', description: 'Gathering more sources...' },
      { step_name: 'Final Analysis', status: 'pending', description: 'Compiling final answer...' },
    ]);

    try {
      // 启动实时获取tracing数据的轮询
      const pollingInterval = setInterval(async () => {
        try {
          const tracingResponse = await axios.get<{steps: TracingStep[]}>('/tracing');
          setTracingData(tracingResponse.data.steps);
        } catch (error) {
          console.error('获取tracing数据时发生错误:', error);
        }
      }, 1000);

      // 执行研究
      const researchResponse = await axios.post<ResearchResponse>('/research', {
        question,
        max_loops: maxLoops
      });

      // 研究完成后清除轮询
      clearInterval(pollingInterval);

      setAnswer(researchResponse.data.answer);
      setSources(researchResponse.data.sources);

      // 更新研究步骤状态为完成
      setResearchSteps(steps =>
        steps.map(step => ({ ...step, status: 'completed' }))
      );

      // 最后一次获取tracing数据
      const tracingResponse = await axios.get<{steps: TracingStep[]}>('/tracing');
      setTracingData(tracingResponse.data.steps);
    } catch (error) {
      console.error('研究过程中发生错误:', error);
      alert('研究过程中发生错误，请查看控制台了解详情。');
    } finally {
      setLoading(false);
    }
  };

  // 模拟步骤进度
  useEffect(() => {
    if (loading && researchSteps.length > 0) {
      const timer = setTimeout(() => {
        setResearchSteps(steps => {
          const newSteps = [...steps];
          if (activeStep < newSteps.length) {
            newSteps[activeStep].status = 'completed';
            if (activeStep + 1 < newSteps.length) {
              newSteps[activeStep + 1].status = 'running';
              setActiveStep(activeStep + 1);
            }
          }
          return newSteps;
        });
      }, 2000);

      return () => clearTimeout(timer);
    }
  }, [activeStep, loading, researchSteps.length]);

  return (
    <div className="App" style={{ 
      padding: '20px', 
      fontFamily: 'Arial, sans-serif',
      backgroundColor: '#121212',
      color: '#e0e0e0',
      minHeight: '100vh'
    }}>
      <div style={{ maxWidth: '1200px', margin: '0 auto' }}>
        <h1 style={{ color: '#ffffff', marginBottom: '30px', fontSize: '2rem' }}>DeepResearch Agent</h1>

        {/* 顶部查询栏 */}
        <div style={{ 
          marginBottom: '20px', 
          display: 'flex', 
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '15px'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', width: '100%' }}>
            <input 
              type="text" 
              value={question} 
              onChange={(e) => setQuestion(e.target.value)} 
              placeholder="输入你的研究问题..." 
              style={{ 
                flex: '1', 
                padding: '12px 15px', 
                borderRadius: '8px', 
                border: '1px solid #333', 
                backgroundColor: '#1e1e1e', 
                color: '#fff',
                fontSize: '16px',
                borderColor: '#1e1e1e',
                outlineColor: '#6200ee',
                outlineWidth: '2px',
                outlineStyle: 'solid',
                outlineOffset: '2px' 
              }}
            />
            <button 
              onClick={handleResearch} 
              disabled={loading || !question}
              style={{ 
                padding: '12px 24px', 
                backgroundColor: loading || !question ? '#333' : '#6200ee',
                color: '#fff',
                border: 'none',
                borderRadius: '8px',
                cursor: loading || !question ? 'not-allowed' : 'pointer',
                fontWeight: 'bold',
                transition: 'background-color 0.3s'
              }}
            >
              {loading ? '研究中...' : '新搜索'}
            </button>
          </div>
        </div>

        {/* 研究过程可视化 */}
        {researchSteps.length > 0 && (
          <div style={{ 
            marginBottom: '30px',
            backgroundColor: '#1e1e1e',
            borderRadius: '12px',
            padding: '20px',
            border: '1px solid #333'
          }}>
            <h2 style={{ color: '#fff', marginBottom: '20px', fontSize: '1.5rem' }}>研究进程</h2>
            <div style={{ marginBottom: '15px' }}>
              {researchSteps.map((step, index) => (
                <div key={index} style={{ marginBottom: '15px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', marginBottom: '5px' }}>
                    <div style={{ 
                      width: '24px', 
                      height: '24px', 
                      borderRadius: '50%',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      marginRight: '12px',
                      backgroundColor: 
                        step.status === 'completed' ? '#00c853' : 
                        step.status === 'running' ? '#2196f3' : '#666'
                    }}>
                      {step.status === 'completed' && '✓'}
                      {step.status === 'running' && '⟳'}
                      {step.status === 'pending' && index + 1}
                    </div>
                    <h3 style={{ color: step.status === 'running' ? '#2196f3' : '#e0e0e0', margin: 0, fontWeight: '600' }}>
                      {step.step_name}
                    </h3>
                  </div>
                  <div style={{ 
                    marginLeft: '36px',
                    padding: '12px',
                    backgroundColor: '#252525',
                    borderRadius: '8px',
                    borderLeft: `3px solid ${
                      step.status === 'completed' ? '#00c853' : 
                      step.status === 'running' ? '#2196f3' : '#666'
                    }`
                  }}>
                    <p style={{ margin: 0, color: '#aaa' }}>{step.description}</p>
                    {step.status === 'running' && (
                      <div style={{ 
                        width: '100%', 
                        height: '4px', 
                        backgroundColor: '#333',
                        marginTop: '10px',
                        borderRadius: '2px',
                        overflow: 'hidden'
                      }}>
                        <div style={{ 
                          width: '70%', 
                          height: '100%', 
                          backgroundColor: '#2196f3',
                          borderRadius: '2px',
                          animation: 'pulse 1.5s infinite'
                        }}></div>
                      </div>
                    )}
                  </div>
                  {index < researchSteps.length - 1 && (
                    <div style={{ marginLeft: '12px', width: '2px', height: '20px', backgroundColor: '#333' }}></div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 研究答案 */}
        {answer && (
          <div style={{ marginBottom: '30px', backgroundColor: '#1e1e1e', borderRadius: '12px', padding: '20px', border: '1px solid #333' }}>
            <h2 style={{ color: '#fff', marginBottom: '15px', fontSize: '1.5rem' }}>研究答案</h2>
            <div style={{ backgroundColor: '#252525', padding: '20px', borderRadius: '8px', whiteSpace: 'pre-wrap', lineHeight: '1.6' }}>
              {answer}
            </div>
          </div>
        )}

        {/* 来源 */}
        {sources.length > 0 && (
          <div style={{ marginBottom: '30px', backgroundColor: '#1e1e1e', borderRadius: '12px', padding: '20px', border: '1px solid #333' }}>
            <h2 style={{ color: '#fff', marginBottom: '15px', fontSize: '1.5rem' }}>来源</h2>
            <ul style={{ listStyle: 'none', padding: 0 }}>
              {sources.map((source, index) => (
                <li key={index} style={{ marginBottom: '15px', paddingBottom: '15px', borderBottom: '1px solid #333' }}>
                  <h3 style={{ color: '#2196f3', margin: '0 0 8px 0' }}>{source.title}</h3>
                  <a 
                    href={source.url} 
                    target="_blank" 
                    rel="noopener noreferrer" 
                    style={{ color: '#03a9f4', textDecoration: 'none', marginBottom: '8px', display: 'inline-block' }}
                  >
                    {source.url}
                  </a>
                  <p style={{ color: '#aaa', margin: 0 }}>{source.content ? source.content.substring(0, 200) : '没有可用内容'}...</p>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* 详细跟踪信息 */}
        {tracingData.length > 0 && (
          <div style={{ 
            marginBottom: '30px',
            backgroundColor: '#1e1e1e',
            borderRadius: '12px',
            padding: '20px',
            border: '1px solid #333'
          }}>
            <h2 style={{ color: '#fff', marginBottom: '20px', fontSize: '1.5rem' }}>详细跟踪信息</h2>
            <div style={{ maxHeight: '600px', overflowY: 'auto', paddingRight: '10px' }}>
              {tracingData.map((step, index) => (
                <div key={index} style={{ marginBottom: '25px', padding: '20px', backgroundColor: '#252525', borderRadius: '8px', borderLeft: '4px solid #2196f3' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '15px' }}>
                    <h3 style={{ color: '#2196f3', margin: 0, fontSize: '1.2rem' }}>步骤 {index + 1}: {step.step_name}</h3>
                    <span style={{ 
                      backgroundColor: step.status === 'completed' ? '#00c853' : step.status === 'running' ? '#2196f3' : '#666',
                      color: '#fff',
                      padding: '4px 10px',
                      borderRadius: '12px',
                      fontSize: '0.8rem'
                    }}>
                      {step.status || '完成'}
                    </span>
                  </div>
                  
                  <div style={{ marginBottom: '15px' }}>
                    <h4 style={{ color: '#e0e0e0', margin: '0 0 8px 0', fontSize: '1rem' }}>事件:</h4>
                    <div style={{ 
                      backgroundColor: '#1e1e1e', 
                      padding: '12px', 
                      borderRadius: '6px',
                      color: '#e0e0e0'
                    }}>
                      {step.event}
                    </div>
                  </div>
                  
                  <div style={{ display: 'flex', gap: '15px', flexWrap: 'wrap' }}>
                    <div style={{ flex: '1 1 400px', marginBottom: '15px' }}>
                      <h4 style={{ color: '#e0e0e0', margin: '0 0 8px 0', fontSize: '1rem' }}>输入:</h4>
                      <pre style={{ 
                        backgroundColor: '#1e1e1e', 
                        padding: '12px', 
                        borderRadius: '6px',
                        overflowX: 'auto',
                        color: '#e0e0e0',
                        fontSize: '0.9rem',
                        maxHeight: '300px',
                        overflowY: 'auto'
                      }}>
                        {JSON.stringify(step.input, null, 2)}
                      </pre>
                    </div>
                    <div style={{ flex: '1 1 400px', marginBottom: '15px' }}>
                      <h4 style={{ color: '#e0e0e0', margin: '0 0 8px 0', fontSize: '1rem' }}>输出:</h4>
                      <pre style={{ 
                        backgroundColor: '#1e1e1e', 
                        padding: '12px', 
                        borderRadius: '6px',
                        overflowX: 'auto',
                        color: '#e0e0e0',
                        fontSize: '0.9rem',
                        maxHeight: '300px',
                        overflowY: 'auto'
                      }}>
                        {JSON.stringify(step.output, null, 2)}
                      </pre>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;