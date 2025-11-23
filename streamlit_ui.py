import streamlit as st
import requests
import json
from datetime import datetime
from config.settings import settings
from utils.logger import logger

# 设置页面配置和自定义CSS
st.set_page_config(
    page_title="代码守护者",
    page_icon="🛡️",
    layout="wide",
)

# 自定义CSS样式
st.markdown("""
<style>
    /* 全局样式 */
    .main {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        min-height: 100vh;
    }
    
    /* 卡片样式 */
    .feature-card {
        background: linear-gradient(145deg, #ffffff 0%, #f8f9ff 100%);
        border-radius: 16px;
        padding: 24px;
        margin-bottom: 20px;
        border: 1px solid rgba(255, 255, 255, 0.2);
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
        backdrop-filter: blur(10px);
        transition: transform 0.3s ease, box-shadow 0.3s ease;
    }
    
    .feature-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 12px 40px rgba(0, 0, 0, 0.15);
    }
    
    /* 标签样式 */
    .feature-tag {
        background: linear-gradient(45deg, var(--tag-color-1), var(--tag-color-2));
        color: white;
        padding: 8px 16px;
        border-radius: 25px;
        text-align: center;
        font-size: 12px;
        font-weight: 600;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
        margin: 4px;
        display: inline-block;
        transition: transform 0.2s ease;
    }
    
    .feature-tag:hover {
        transform: scale(1.05);
    }
    
    /* 标题样式 */
    .main-title {
        color: #2c3e50;
        text-align: center;
        font-weight: 700;
        text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.1);
    }
    
    /* 侧边栏样式 */
    .css-1d391kg {
        background: linear-gradient(180deg, #f8f9fa 0%, #e9ecef 100%);
    }
    
    /* 按钮样式 */
    .stButton > button {
        background: linear-gradient(45deg, #667eea, #764ba2);
        color: white;
        border: none;
        border-radius: 12px;
        padding: 12px 24px;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(102, 126, 234, 0.4);
    }
    
    /* 输入框样式 */
    .stTextInput > div > div > input {
        border-radius: 8px;
        border: 2px solid #e9ecef;
        transition: border-color 0.3s ease;
    }
    
    .stTextInput > div > div > input:focus {
        border-color: #667eea;
        box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
    }
</style>
""", unsafe_allow_html=True)

# 主标题
st.markdown("<h1 class='main-title'>🛡️ 代码守护者：AI驱动的PR审查系统</h1>", unsafe_allow_html=True)
st.markdown("---")

# 侧边栏
with st.sidebar:
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 20px;
        border-radius: 16px;
        text-align: center;
        margin-bottom: 20px;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
    ">
        <h2>⚙️ 控制面板</h2>
        <p style="margin-top: 10px; opacity: 0.9;">AI代码审查配置中心</p>
    </div>
    """, unsafe_allow_html=True)
    
    api_url = st.text_input(
        "🔗 API地址",
        value="http://localhost:8000",
        help="后端API服务地址"
    )

    mode = st.radio(
        "🎯 选择模式",
        ["📝 手动审查", "🔗 GitHub获取", "📚 审查历史"],
        help="选择审查模式或查看历史记录",
        index=0
    )

# 主要内容
if mode == "📝 手动审查":
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 20px;
        border-radius: 16px;
        margin-bottom: 20px;
        text-align: center;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
    ">
        <h2>📝 手动代码审查</h2>
        <p style="margin-top: 10px; opacity: 0.9;">提交您的代码进行AI智能分析</p>
    </div>
    """, unsafe_allow_html=True)

    # 项目信息卡片
    st.markdown("""
    <div class="feature-card">
        <h3>📋 项目信息</h3>
        <p style="color: #6c757d; margin-top: 10px;">请填写要审查的代码仓库和PR基本信息</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:
        repo_name = st.text_input(
            "🏗️ 仓库名称",
            placeholder="owner/repo",
            help="GitHub仓库格式：owner/repo"
        )

    with col2:
        pr_number = st.number_input(
            "🔢 PR编号",
            min_value=1,
            help="Pull Request编号",
            key="manual_pr_number"
        )

    pr_title = st.text_input("📌 PR标题", placeholder="PR的简要标题")
    pr_description = st.text_area("📝 PR描述", placeholder="详细描述", height=100)

    # 代码差异配置卡片
    st.markdown("""
    <div class="feature-card">
        <h3>🔧 代码差异配置</h3>
        <p style="color: #6c757d; margin-top: 10px;">选择代码差异的输入方式</p>
    </div>
    """, unsafe_allow_html=True)
    
    # 添加获取diff的帮助说明
    with st.expander("💡 如何获取代码差异？", expanded=False):
        st.markdown("""
        ### 📋 方法一：使用git命令（推荐）
        
        1. **克隆您的仓库**
        ```bash
        git clone <您的仓库URL>
        cd <仓库目录>
        ```
        
        2. **获取当前工作目录的差异**
        ```bash
        git diff
        ```
        
        3. **获取特定分支的差异**
        ```bash
        git diff main..feature-branch
        ```
        
        ### 📋 方法二：从GitHub网页获取
        
        1. **打开您的GitHub仓库**
        2. **切换到Pull Request页面**
        3. **选择要审查的PR**
        4. **点击"Files changed"标签**
        5. **点击"View file"旁边的"..."按钮**
        6. **选择"View file" -> "Raw"查看纯文本差异**
        
        ### ⚠️ 注意事项
        
        - 请确保粘贴的是完整的git diff输出
        - 差异内容应该包含 `diff --git`、`---`、`+++` 等标记
        - 如果差异内容为空，请检查是否有实际的代码变更
        """)

    # 手动审查模式只支持粘贴差异
    diff = st.text_area("💻 代码差异", placeholder="在此粘贴您的git差异", height=300, key="manual_diff")
    
    # 添加diff格式验证提示
    if diff:
        # 检查是否包含基本的git diff格式
        has_diff_format = any(
            line.startswith(('diff --git', '---', '+++', '@@', '+', '-'))
            for line in diff.split('\n')
        )
        
        if not has_diff_format:
            st.warning("⚠️ 您粘贴的内容看起来不是有效的git diff格式。请确保粘贴的是git diff输出。")
            st.info("💡 提示：您可以在终端运行 `git diff` 命令来获取正确的diff格式。")
        else:
            st.success("✅ 检测到有效的git diff格式")

    # 验证是否有有效的diff格式
    has_valid_diff = False
    if diff:
        has_valid_diff = any(
            line.startswith(('diff --git', '---', '+++', '@@', '+', '-'))
            for line in diff.split('\n')
        )
    
    if st.button("🚀 开始审查", use_container_width=True, disabled=not has_valid_diff):
        if not repo_name or not pr_title or not diff:
            st.error("请填写所有必填字段")
        else:
            with st.spinner("🔍 正在分析代码..."):
                try:
                    payload = {
                        "repo_name": repo_name,
                        "pr_number": pr_number,
                        "pr_title": pr_title,
                        "pr_description": pr_description,
                        "diff": diff,
                    }

                    response = requests.post(
                        f"{api_url}/review",
                        json=payload,
                        timeout=600
                    )

                    if response.status_code == 200:
                        result = response.json()

                        st.success(f"✅ 审查完成！")

                        # 显示统计信息
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("发现问题", result.get("findings_count", 0))
                        with col2:
                            st.metric("耗时", f"{result.get('duration', 0):.2f}秒")
                        with col3:
                            st.metric("状态", result.get("status"))

                        st.divider()

                        # 显示完整报告
                        report_content = result.get("report", "")
                        
                        # 调试信息
                        with st.expander("🔍 调试信息"):
                            st.json({
                                "response_keys": list(result.keys()),
                                "report_length": len(report_content),
                                "report_empty": not report_content,
                                "findings_count": result.get("findings_count", 0),
                                "status": result.get("status"),
                            })
                        
                        if not report_content:
                            report_content = "未生成审查报告，请检查审查过程是否正常完成。"
                            st.warning("⚠️ 报告内容为空，可能是审查过程中出现了问题。")
                        
                        st.subheader("📋 审查报告")
                        st.markdown(report_content)

                        # 下载报告
                        if report_content and report_content != "未生成审查报告，请检查审查过程是否正常完成。":
                            # 确保报告内容不为空
                            if not report_content.strip():
                                report_content = "审查报告为空，建议重新审查。"
                            
                            st.download_button(
                                label="📥 下载报告",
                                data=report_content,
                                file_name=f"review_{repo_name}_{pr_number}.md",
                                mime="text/markdown",
                                help=f"下载报告文件，大小: {len(report_content)} 字符"
                            )
                        else:
                            st.info("⚠️ 暂无可下载的报告内容")

                    else:
                        st.error(f"错误：{response.status_code} - {response.text}")

                except requests.exceptions.Timeout:
                    st.error("❌ 审查超时（>10分钟）。请尝试使用较小的差异内容。")
                except Exception as e:
                    st.error(f"❌ 错误：{str(e)}")
    
    # 显示按钮状态提示
    if not has_valid_diff:
        st.warning("⚠️ 请粘贴有效的git diff格式内容后，再点击'开始审查'按钮")

elif mode == "🔗 GitHub获取":
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 20px;
        border-radius: 16px;
        margin-bottom: 20px;
        text-align: center;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
    ">
        <h2>🔗 GitHub PR 获取</h2>
        <p style="margin-top: 10px; opacity: 0.9;">从GitHub自动获取PR信息进行AI智能分析</p>
    </div>
    """, unsafe_allow_html=True)

    # GitHub获取功能
    with st.container():
        st.markdown("""
        <div class="feature-card">
            <h3>🔗 GitHub PR 信息</h3>
            <p style="color: #6c757d; margin-top: 10px;">请提供GitHub仓库和PR信息</p>
        </div>
        """, unsafe_allow_html=True)
        
        github_repo = st.text_input(
            "🏗️ GitHub仓库",
            placeholder="owner/repo",
            help="GitHub仓库格式：owner/repo"
        )
        
        github_pr = st.number_input(
            "🔢 PR编号",
            min_value=1,
            help="Pull Request编号",
            key="github_pr_number"
        )
        
        # 添加GitHub Token输入
        github_token = st.text_input(
            "🔑 GitHub Token (可选)",
            placeholder="个人访问令牌",
            type="password",
            help="GitHub个人访问令牌，用于访问私有仓库"
        )
        
        # 获取PR信息按钮
        if st.button("📥 获取PR信息", use_container_width=True):
            if not github_repo or not github_pr:
                st.error("请填写GitHub仓库名称和PR编号")
            else:
                with st.spinner("🔍 正在从GitHub获取PR信息..."):
                    try:
                        # 构建请求参数
                        payload = {
                            "repo_name": github_repo,
                            "pr_number": github_pr
                        }
                        
                        # 设置请求头，如果提供了token则添加认证
                        headers = {}
                        if github_token:
                            headers["Authorization"] = f"token {github_token}"
                        
                        response = requests.post(
                            f"{api_url}/github/pr",
                            json=payload,
                            headers=headers,
                            timeout=60
                        )
                        
                        if response.status_code == 200:
                            pr_data = response.json()
                            
                            st.success(f"✅ 成功获取PR信息！")
                            
                            # 显示PR基本信息
                            with st.expander("📋 PR基本信息", expanded=True):
                                st.markdown(f"""
                                **标题**: {pr_data.get('title', '')}
                                
                                **状态**: {pr_data.get('state', '')}
                                
                                **作者**: {pr_data.get('user', '')}
                                
                                **URL**: [{pr_data.get('html_url', '')}]({pr_data.get('html_url', '')})
                                
                                **创建时间**: {pr_data.get('created_at', '')}
                                
                                **更新时间**: {pr_data.get('updated_at', '')}
                                """)
                                
                                if pr_data.get('body'):
                                    st.markdown("**描述**:")
                                    st.markdown(pr_data['body'])
                            
                            # 显示获取到的文件信息
                            files = pr_data.get('files', [])
                            if files:
                                with st.expander("📁 修改的文件", expanded=False):
                                    for file in files:
                                        file_status = file.get('status', '')
                                        status_icon = "📝" if file_status == "modified" else "➕" if file_status == "added" else "❌"
                                        st.markdown(f"{status_icon} **{file.get('filename', '')}** ({file_status})")
                                        st.caption(f"增加: {file.get('additions', 0)} | 删除: {file.get('deletions', 0)} | 变更: {file.get('changes', 0)}")
                            
                            # 显示diff预览
                            diff = pr_data.get('diff', '')
                            if diff:
                                with st.expander("🔍 代码差异预览", expanded=False):
                                    st.code(diff[:2000] + "..." if len(diff) > 2000 else diff, language="diff")
                            
                            # 保存PR信息以便审查
                            st.session_state['github_data'] = {
                                'repo_name': github_repo,
                                'pr_number': github_pr,
                                'pr_title': pr_data.get('title', ''),
                                'pr_description': pr_data.get('body', ''),
                                'diff': diff,
                                'files': files
                            }
                            
                            st.success("✅ PR信息已获取，可以开始审查！")
                        else:
                            error_msg = response.json().get('detail', '未知错误') if response.headers.get('content-type', '').startswith('application/json') else response.text
                            st.error(f"❌ 获取PR信息失败：{error_msg}")
                            
                    except requests.exceptions.Timeout:
                        st.error("❌ 请求超时，请检查网络连接或重试")
                    except Exception as e:
                        st.error(f"❌ 错误：{str(e)}")
        
        # 显示审查按钮 - 独立于获取PR信息的按钮
        if 'github_data' in st.session_state:
            if st.button("🚀 开始审查此PR", use_container_width=True):
                github_data = st.session_state.get('github_data')
                # 验证必要的数据是否存在
                if not github_data or not github_data.get('diff'):
                    st.error("❌ 错误：PR差异内容为空，无法进行审查")
                    st.info("💡 提示：请确保PR包含代码变更，或尝试重新获取PR信息")
                else:
                    with st.spinner("🔍 正在分析代码..."):
                        try:
                            payload = {
                                "repo_name": github_data['repo_name'],
                                "pr_number": github_data['pr_number'],
                                "pr_title": github_data['pr_title'],
                                "pr_description": github_data['pr_description'],
                                "diff": github_data['diff'],
                                "files": github_data.get('files', [])
                            }

                            logger.info(f"Starting review for {github_data['repo_name']}#{github_data['pr_number']}")
                            logger.info(f"Diff length: {len(github_data['diff'])}")

                            response = requests.post(
                                f"{api_url}/review",
                                json=payload,
                                timeout=600
                            )

                            logger.info(f"Review API response status: {response.status_code}")

                            if response.status_code == 200:
                                result = response.json()

                                st.success(f"✅ 审查完成！")

                                # 显示统计信息
                                col1, col2, col3 = st.columns(3)
                                with col1:
                                    st.metric("发现问题", result.get("findings_count", 0))
                                with col2:
                                    st.metric("耗时", f"{result.get('duration', 0):.2f}秒")
                                with col3:
                                    st.metric("状态", result.get("status"))

                                st.divider()

                                # 显示完整报告
                                report_content = result.get("report", "")
                                
                                # 调试信息
                                with st.expander("🔍 调试信息"):
                                    st.json({
                                        "response_keys": list(result.keys()),
                                        "report_length": len(report_content),
                                        "report_empty": not report_content,
                                        "findings_count": result.get("findings_count", 0),
                                        "status": result.get("status"),
                                    })
                                
                                if not report_content:
                                    report_content = "未生成审查报告，请检查审查过程是否正常完成。"
                                    st.warning("⚠️ 报告内容为空，可能是审查过程中出现了问题。")
                                
                                st.subheader("📋 审查报告")
                                st.markdown(report_content)

                                # 下载报告
                                if report_content and report_content != "未生成审查报告，请检查审查过程是否正常完成。":
                                    # 确保报告内容不为空
                                    if not report_content.strip():
                                        report_content = "审查报告为空，建议重新审查。"
                                
                                    st.download_button(
                                        label="📥 下载报告",
                                        data=report_content,
                                        file_name=f"review_{github_data['repo_name']}_{github_data['pr_number']}.md",
                                        mime="text/markdown",
                                        help=f"下载报告文件，大小: {len(report_content)} 字符"
                                    )
                                else:
                                    st.info("⚠️ 暂无可下载的报告内容")

                            else:
                                st.error(f"错误：{response.status_code} - {response.text}")

                        except requests.exceptions.Timeout:
                            st.error("❌ 审查超时（>10分钟）。请尝试使用较小的差异内容。")
                        except Exception as e:
                            st.error(f"❌ 错误：{str(e)}")
        else:
            st.warning("⚠️ 请先获取PR信息后再开始审查")

elif mode == "📚 审查历史":
    st.markdown("""
    <div style="
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 20px;
        border-radius: 16px;
        margin-bottom: 20px;
        text-align: center;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
    ">
        <h2>📚 审查历史</h2>
        <p style="margin-top: 10px; opacity: 0.9;">查看和分析历史审查记录</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="feature-card">
        <h3>🔍 历史记录搜索</h3>
        <p style="color: #6c757d; margin-top: 10px;">搜索特定的仓库或PR审查记录</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        search_repo = st.text_input("🏗️ 搜索仓库", placeholder="owner/repo")
    with col2:
        search_pr = st.number_input("🔢 搜索PR编号", value=0, min_value=0)
    
    # 添加刷新按钮
    refresh_button = st.button("🔄 刷新数据", key="refresh_history")
    
    # 获取审查历史数据
    history_data = None
    try:
        if refresh_button or 'history_data' not in st.session_state:
            # 构建查询参数
            params = {
                "limit": 50,
                "offset": 0
            }
            
            if search_repo:
                params["repo_name"] = search_repo
            if search_pr > 0:
                params["pr_number"] = search_pr
            
            # 获取历史数据
            response = requests.get(f"{api_url}/reviews", params=params)
            
            if response.status_code == 200:
                history_data = response.json()
                st.session_state['history_data'] = history_data
                st.success(f"✅ 成功加载 {history_data['total']} 条审查记录")
            else:
                st.error(f"❌ 加载历史数据失败：{response.status_code} - {response.text}")
                
        # 如果已经有数据在session中，直接使用
        elif 'history_data' in st.session_state:
            history_data = st.session_state['history_data']
            
    except Exception as e:
        st.error(f"❌ 加载历史数据出错：{str(e)}")
    
    # 如果有历史数据，显示表格
    if history_data and history_data.get('reviews'):
        reviews = history_data['reviews']
        
        # 显示统计信息
        st.subheader("📊 审查统计")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("总审查次数", history_data.get('total', 0))
        with col2:
            st.metric("显示记录数", len(reviews))
        with col3:
            st.metric("最后更新", datetime.now().strftime("%Y-%m-%d %H:%M"))
        
        # 创建审查记录表格
        st.subheader("📋 审查历史记录")
        
        # 定义表格列
        table_data = []
        for review in reviews:
            table_data.append({
                "ID": review['id'],
                "仓库": review['repo_name'],
                "PR编号": review['pr_number'],
                "PR标题": review['pr_title'][:50] + "..." if len(review['pr_title'] or "") > 50 else review['pr_title'],
                "发现问题": review['findings_count'],
                "创建时间": review['created_at'][:19] if review['created_at'] else "未知",
                "操作": "查看详情"
            })
        
        # 使用st.dataframe显示数据
        df = st.dataframe(
            table_data,
            column_config={
                "ID": st.column_config.NumberColumn("ID", help="审查记录ID"),
                "仓库": st.column_config.TextColumn("仓库", help="仓库名称"),
                "PR编号": st.column_config.NumberColumn("PR编号", help="Pull Request编号"),
                "PR标题": st.column_config.TextColumn("PR标题", help="PR标题"),
                "发现问题": st.column_config.NumberColumn("发现问题", help="发现问题数量"),
                "创建时间": st.column_config.TextColumn("创建时间", help="审查创建时间"),
                "操作": st.column_config.TextColumn("操作", help="点击查看详细报告")
            },
            use_container_width=True,
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row"
        )
        
        # 处理行选择事件
        if df['selection']['rows']:
            selected_row = df['selection']['rows'][0]
            review_id = table_data[selected_row]['ID']
            review_info = reviews[selected_row]
            
            # 显示详细信息
            with st.expander(f"📝 审查详情 - {review_info['repo_name']}#{review_info['pr_number']}", expanded=True):
                # 基本信息
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown(f"""
                    **仓库**: {review_info['repo_name']}
                    
                    **PR编号**: #{review_info['pr_number']}
                    
                    **PR标题**: {review_info['pr_title']}
                    """)
                
                with col2:
                    st.markdown(f"""
                    **发现问题**: {review_info['findings_count']}
                    
                    **创建时间**: {review_info['created_at'][:19] if review_info['created_at'] else '未知'}
                    
                    **更新时间**: {review_info['updated_at'][:19] if review_info['updated_at'] else '未知'}
                    """)
                
                # PR链接
                if review_info.get('pr_url'):
                    st.markdown(f"[🔗 查看PR]({review_info['pr_url']})")
                
                # 查看完整报告
                if st.button("📋 查看完整报告", key=f"report_{review_id}"):
                    try:
                        # 获取完整的审查报告
                        report_response = requests.get(f"{api_url}/review/{review_id}")
                        
                        if report_response.status_code == 200:
                            report_data = report_response.json()
                            
                            st.markdown("### 📋 完整审查报告")
                            
                            # 显示报告内容
                            report_content = report_data.get('report', '')
                            if report_content:
                                st.markdown(report_content)
                                
                                # 提供下载按钮
                                st.download_button(
                                    label="📥 下载报告",
                                    data=report_content,
                                    file_name=f"review_{review_info['repo_name']}_{review_info['pr_number']}.md",
                                    mime="text/markdown",
                                    help=f"下载完整报告文件"
                                )
                            else:
                                st.warning("⚠️ 未找到审查报告内容")
                        else:
                            st.error(f"❌ 获取报告失败：{report_response.status_code}")
                            
                    except Exception as e:
                        st.error(f"❌ 获取报告出错：{str(e)}")
                
                # 删除记录
                if st.button("🗑️ 删除审查记录", key=f"delete_{review_id}", type="secondary"):
                    try:
                        delete_response = requests.delete(f"{api_url}/reviews/{review_id}")
                        
                        if delete_response.status_code == 200:
                            st.success("✅ 审查记录已删除")
                            # 清除session中的数据
                            if 'history_data' in st.session_state:
                                del st.session_state['history_data']
                            # 刷新页面
                            st.rerun()
                        else:
                            st.error(f"❌ 删除失败：{delete_response.status_code}")
                            
                    except Exception as e:
                        st.error(f"❌ 删除出错：{str(e)}")
        
        # 添加分页功能
        st.subheader("📄 分页控制")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            # 上一页
            if st.button("⬅️ 上一页", disabled=history_data.get('offset', 0) == 0):
                offset = max(0, history_data.get('offset', 0) - 50)
                params = {
                    "limit": 50,
                    "offset": offset
                }
                if search_repo:
                    params["repo_name"] = search_repo
                if search_pr > 0:
                    params["pr_number"] = search_pr
                
                response = requests.get(f"{api_url}/reviews", params=params)
                if response.status_code == 200:
                    history_data = response.json()
                    st.session_state['history_data'] = history_data
                    st.rerun()
        
        with col2:
            # 页码显示
            current_page = (history_data.get('offset', 0) // 50) + 1
            total_pages = (history_data.get('total', 0) + 49) // 50
            st.markdown(f"**第 {current_page} 页 / 共 {total_pages} 页**")
        
        with col3:
            # 下一页
            if st.button("下一页 ➡️", disabled=history_data.get('offset', 0) + 50 >= history_data.get('total', 0)):
                offset = history_data.get('offset', 0) + 50
                params = {
                    "limit": 50,
                    "offset": offset
                }
                if search_repo:
                    params["repo_name"] = search_repo
                if search_pr > 0:
                    params["pr_number"] = search_pr
                
                response = requests.get(f"{api_url}/reviews", params=params)
                if response.status_code == 200:
                    history_data = response.json()
                    st.session_state['history_data'] = history_data
                    st.rerun()
        
        # 显示统计图表
        try:
            # 获取统计数据
            stats_response = requests.get(f"{api_url}/reviews/stats")
            
            if stats_response.status_code == 200:
                stats_data = stats_response.json()
                
                st.subheader("📈 审查统计图表")
                
                # 总览统计
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("总审查次数", stats_data.get('total_reviews', 0))
                with col2:
                    st.metric("平均发现问题数", stats_data.get('avg_findings', 0))
                with col3:
                    st.metric("活跃仓库数", len(stats_data.get('repo_stats', [])))
                
                # 仓库统计图表
                if stats_data.get('repo_stats'):
                    st.markdown("### 🏗️ 仓库审查统计")
                    
                    repo_df = st.dataframe(
                        stats_data['repo_stats'],
                        column_config={
                            "repo_name": st.column_config.TextColumn("仓库名称"),
                            "review_count": st.column_config.NumberColumn("审查次数"),
                            "avg_findings": st.column_config.NumberColumn("平均发现问题")
                        },
                        use_container_width=True,
                        hide_index=True
                    )
                
                # 月度统计图表
                if stats_data.get('monthly_stats'):
                    st.markdown("### 📅 月度审查统计")
                    
                    monthly_df = st.dataframe(
                        stats_data['monthly_stats'],
                        column_config={
                            "month": st.column_config.TextColumn("月份"),
                            "review_count": st.column_config.NumberColumn("审查次数"),
                            "avg_findings": st.column_config.NumberColumn("平均发现问题")
                        },
                        use_container_width=True,
                        hide_index=True
                    )
        except Exception as e:
            st.warning(f"⚠️ 无法加载统计数据：{str(e)}")
    else:
        st.info("📭 暂无审查历史记录")

# 底部信息
st.divider()

# 主标题
st.markdown("<h2 style='text-align: center; color: #2c3e50; margin-bottom: 30px;'>🛡️ 系统特性展示</h2>", unsafe_allow_html=True)

# 创建美观的卡片样式
def create_info_card(title, icon, description, features):
    """创建信息卡片"""
    with st.container():
        st.markdown(f"""
        <div class="feature-card">
            <h3 style="color: #495057; margin-bottom: 15px;">{icon} {title}</h3>
            <p style="color: #6c757d; margin-bottom: 20px; font-size: 14px; line-height: 1.5;">{description}</p>
        </div>
        """, unsafe_allow_html=True)
        
        # 使用原生Streamlit组件显示特性 - 改进布局
        if len(features) <= 3:
            cols = st.columns(len(features))
            for i, (feature, color1, color2) in enumerate(features):
                with cols[i]:
                    st.markdown(f"""
                    <div style="
                        background: linear-gradient(45deg, {color1}, {color2});
                        color: white;
                        padding: 12px 16px;
                        border-radius: 25px;
                        text-align: center;
                        font-size: 13px;
                        font-weight: 600;
                        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
                        margin: 5px 0;
                        transition: transform 0.2s ease;
                    ">
                        {feature}
                    </div>
                    """, unsafe_allow_html=True)
        else:
            # 对于超过3个特性的情况，使用两行布局
            cols1 = st.columns(3)
            cols2 = st.columns(len(features) - 3)
            
            for i in range(3):
                with cols1[i]:
                    feature, color1, color2 = features[i]
                    st.markdown(f"""
                    <div style="
                        background: linear-gradient(45deg, {color1}, {color2});
                        color: white;
                        padding: 12px 16px;
                        border-radius: 25px;
                        text-align: center;
                        font-size: 13px;
                        font-weight: 600;
                        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
                        margin: 5px 0;
                        transition: transform 0.2s ease;
                    ">
                        {feature}
                    </div>
                    """, unsafe_allow_html=True)
            
            for i in range(3, len(features)):
                with cols2[i - 3]:
                    feature, color1, color2 = features[i]
                    st.markdown(f"""
                    <div style="
                        background: linear-gradient(45deg, {color1}, {color2});
                        color: white;
                        padding: 12px 16px;
                        border-radius: 25px;
                        text-align: center;
                        font-size: 13px;
                        font-weight: 600;
                        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
                        margin: 5px 0;
                        transition: transform 0.2s ease;
                    ">
                        {feature}
                    </div>
                    """, unsafe_allow_html=True)

# 三列布局
col1, col2, col3 = st.columns([1, 1, 1])

with col1:
    create_info_card(
        "关于系统",
        "📖",
        "基于多代理架构的AI驱动PR审查平台，从多个维度深度分析代码变更",
        [
            ("🔍 静态分析", "#1976d2", "#42a5f5"),
            ("🔐 安全检查", "#7b1fa2", "#ba68c8"),
            ("📊 逻辑审查", "#388e3c", "#66bb6a"),
            ("🏗️ 架构评估", "#f57c00", "#ff9800")
        ]
    )

with col2:
    create_info_card(
        "核心功能",
        "🎯",
        "提供全方位的代码审查服务，确保代码质量和安全性",
        [
            ("✅ 多代理分析", "#2e7d32", "#4caf50"),
            ("✅ 深度代码理解", "#1565c0", "#2196f3"),
            ("✅ 安全漏洞检测", "#c62828", "#f44336"),
            ("✅ 性能问题识别", "#f9a825", "#ffc107"),
            ("✅ 最佳实践检查", "#558b2f", "#8bc34a"),
            ("✅ 上下文建议", "#c2185b", "#e91e63")
        ]
    )

with col3:
    create_info_card(
        "技术架构",
        "⚙️",
        "采用现代化技术栈构建的高性能AI应用",
        [
            ("🐍 Python + FastAPI", "#2e7d32", "#4caf50"),
            ("🤖 LangGraph + 智谱AI", "#1565c0", "#2196f3"),
            ("🔗 GitHub集成", "#7b1fa2", "#ba68c8"),
            ("💾 PostgreSQL", "#00796b", "#009688"),
            ("🎨 Streamlit界面", "#ef6c00", "#ff5722")
        ]
    )

# 页脚
st.divider()
st.markdown("""
<div style="
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    padding: 30px;
    border-radius: 16px;
    text-align: center;
    margin-top: 20px;
    box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
">
    <h3 style="margin-bottom: 15px;">🛡️ 代码守护者</h3>
    <p style="margin-bottom: 10px; opacity: 0.9;">让AI为您的代码质量保驾护航</p>
    <p style="font-size: 14px; opacity: 0.8;">Built with ❤️ using cutting-edge AI technology</p>
</div>
""", unsafe_allow_html=True)