ecom-agent-system/
├── README.md                                 # 项目说明文档：介绍系统功能、技术栈、快速启动步骤、API文档地址
├── docker-compose.yml                       # 容器编排配置：定义并运行主Agent、Redis、MCP Servers、前端等所有服务
├── .env.example                              # 环境变量示例：存放LLM API密钥、MCP Server启动命令、数据库连接等敏感配置
├── requirements.txt                          # Python依赖清单：列出FastAPI、MCP SDK、pandas、scikit-learn、openai、chromadb等库
│
├── backend/                                  # 后端代码根目录
│   ├── main.py                               # FastAPI应用入口：创建主Agent实例，注册路由，配置CORS，定义健康检查接口
│   ├── routers/                              # API路由层
│   │   ├── __init__.py                       # 路由包初始化文件
│   │   ├── customer_assist.py                # 客服辅助路由：处理 /api/v1/customer-assist 请求，调用客服Agent生成建议回复
│   │   └── return_analysis.py                # 退货分析路由：处理 /api/v1/return-analysis 请求，调用退货Agent返回聚类报表
│   ├── agents/                               # 子Agent实现（MCP Client）
│   │   ├── __init__.py                       # Agent包初始化文件
│   │   ├── customer_assist_agent.py          # 客服辅助Agent：通过MCP Client调用订单、知识库等服务，结合LLM生成建议回复
│   │   └── return_analysis_agent.py          # 退货分析Agent：通过MCP Client调用退货服务，执行聚类分析和异常检测
│   ├── mcp_servers/                          # MCP Server实现（工具层）
│   │   ├── __init__.py                       # MCP Server包初始化文件
│   │   ├── order_server.py                   # 订单服务MCP Server：提供订单状态、物流信息查询工具
│   │   ├── return_server.py                  # 退货服务MCP Server：提供退货订单数据、聚类分析工具
│   │   ├── knowledge_server.py               # 知识库服务MCP Server：提供向量检索、FAQ匹配工具
│   │   └── user_profile_server.py            # 用户画像服务MCP Server：提供脱敏的用户历史退货、投诉记录查询
│   ├── models/                               # Pydantic数据模型
│   │   ├── __init__.py                       # 模型包初始化文件
│   │   └── schemas.py                        # 定义请求/响应的数据结构：客服辅助、退货分析等接口的输入输出格式
│   ├── utils/                                # 辅助工具函数
│   │   ├── __init__.py                       # 工具包初始化文件
│   │   └── db.py                             # 数据库连接与模拟数据加载：提供订单、退货、对话等数据的读取接口
│   └── data/                                 # 模拟数据文件（开发测试用）
│       ├── orders.csv                        # 订单模拟数据：order_id, status, tracking
│       ├── returns.csv                       # 退货模拟数据：order_id, return_reason_text, product_sku, return_date
│       ├── conversations.csv                 # 客服对话模拟数据：session_id, user_message, agent_reply, timestamp
│       └── knowledge.json                    # 知识库模拟数据：FAQ条目、内部文档摘要
│
├── frontend/                                 # 前端工作台（React + Vite）
│   ├── package.json                          # 前端依赖管理：定义react、antd、echarts、axios等包及脚本命令
│   ├── vite.config.js                        # Vite构建配置：设置开发服务器端口、代理、插件等
│   ├── index.html                            # 前端入口HTML文件
│   └── src/                                  # 前端源码目录
│       ├── App.jsx                           # 根组件：定义Tabs布局，集成客服辅助、退货分析、自然语言查询三个面板
│       ├── main.jsx                          # 前端入口脚本：渲染React应用到DOM
│       ├── components/                       # UI组件目录
│       │   ├── CustomerAssistPanel.jsx       # 客服辅助面板组件：展示对话历史，调用API生成建议回复，显示情绪分和推荐动作
│       │   ├── ReturnAnalysisPanel.jsx       # 退货分析面板组件：提供筛选器，调用API展示聚类饼图、异常原因表格
│       │   └── NaturalQuery.jsx              # 自然语言查询组件：允许员工输入自然语言，路由到对应Agent并展示结果
│       └── api.js                            # API请求封装：配置axios基础URL、超时、拦截器
│
└── scripts/                                  # 辅助脚本目录
    ├── run_mcp_servers.sh                    # 启动所有MCP Server的Shell脚本：按顺序或并发运行order_server等
    └── seed_data.py                          # 初始化模拟数据的脚本：生成CSV和JSON文件，填充测试数据