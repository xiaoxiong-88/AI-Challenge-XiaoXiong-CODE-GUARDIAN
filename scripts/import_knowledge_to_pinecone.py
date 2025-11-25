#!/usr/bin/env python3
"""
将知识库导入Pinecone向量数据库
"""

import json
import os
import sys
from datetime import datetime
from typing import List, Dict, Any

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import settings
import pinecone

class KnowledgeBaseImporter:
    """知识库导入器"""
    
    def __init__(self):
        self.pc = pinecone.Pinecone(
            api_key=settings.PINECONE_API_KEY,
            source_tag="code-guardian"
        )
        self.index_name = settings.PINECONE_INDEX
        
    def create_index_if_not_exists(self):
        """如果索引不存在则创建"""
        try:
            # 检查索引是否存在
            existing_indexes = self.pc.list_indexes()
            index_names = [index.name for index in existing_indexes.indexes]
            
            if self.index_name not in index_names:
                print(f"🔧 创建Pinecone索引: {self.index_name}")
                
                # 创建新索引
                self.pc.create_index(
                    name=self.index_name,
                    dimension=1536,  # OpenAI embedding维度
                    metric="cosine",
                    spec={
                        "serverless": {
                            "cloud": "aws",
                            "region": "us-east-1"
                        }
                    }
                )
                
                print("✅ 索引创建成功")
            else:
                print(f"✅ 索引已存在: {self.index_name}")
            
            # 连接到索引
            self.index = self.pc.Index(self.index_name, host=settings.PINECONE_HOST)
            return True
            
        except Exception as e:
            print(f"❌ 创建索引失败: {e}")
            return False
    
    def load_knowledge_base(self) -> List[Dict[str, Any]]:
        """加载知识库数据"""
        try:
            with open("data/knowledge_base.json", "r", encoding="utf-8") as f:
                knowledge_base = json.load(f)
            
            print(f"📚 加载知识库成功，共 {len(knowledge_base)} 条记录")
            return knowledge_base
            
        except FileNotFoundError:
            print("❌ 知识库文件不存在，请先运行 prepare_knowledge_data.py")
            return []
        except Exception as e:
            print(f"❌ 加载知识库失败: {e}")
            return []
    
    def prepare_text_for_embedding(self, knowledge_item: Dict[str, Any]) -> str:
        """准备用于嵌入的文本"""
        # 组合标题、描述和修复方案
        text_parts = [
            knowledge_item.get("title", ""),
            knowledge_item.get("description", ""),
        ]
        
        # 添加修复方案或优化建议
        if "remediation" in knowledge_item:
            text_parts.append(knowledge_item["remediation"])
        elif "refactoring" in knowledge_item:
            text_parts.append(knowledge_item["refactoring"])
        elif "validation" in knowledge_item:
            text_parts.append(knowledge_item["validation"])
        elif "optimization" in knowledge_item:
            text_parts.append(knowledge_item["optimization"])
        
        # 添加示例信息
        if "examples" in knowledge_item:
            for example in knowledge_item["examples"][:1]:  # 只取第一个示例
                text_parts.append(f"示例: {example}")
        
        # 组合成最终文本
        combined_text = " | ".join(text_parts)
        return combined_text
    
    def create_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """批量创建嵌入向量"""
        try:
            # 使用随机向量作为示例（实际应该调用真实的embedding API）
            import random
            embeddings = []
            vector_dim = settings.PINECONE_DIMENSIONS  # 使用配置的维度
            
            for text in texts:
                # 生成模拟的指定维度向量
                embedding = [random.uniform(-1, 1) for _ in range(vector_dim)]
                embeddings.append(embedding)
            
            print(f"🔢 已生成 {len(embeddings)} 个{vector_dim}维嵌入向量")
            return embeddings
            
        except Exception as e:
            print(f"❌ 创建嵌入向量失败: {e}")
            return []
    
    def import_to_pinecone(self, knowledge_base: List[Dict[str, Any]], batch_size: int = 10):
        """批量导入知识库到Pinecone"""
        if not knowledge_base:
            print("❌ 知识库为空，无法导入")
            return False
        
        total_count = len(knowledge_base)
        success_count = 0
        
        print(f"🚀 开始导入知识库到Pinecone，共 {total_count} 条记录")
        
        # 分批处理
        for i in range(0, total_count, batch_size):
            batch = knowledge_base[i:i + batch_size]
            batch_number = (i // batch_size) + 1
            total_batches = (total_count + batch_size - 1) // batch_size
            
            print(f"📦 处理批次 {batch_number}/{total_batches} ({len(batch)} 条记录)")
            
            # 准备文本
            texts = []
            for item in batch:
                text = self.prepare_text_for_embedding(item)
                texts.append(text)
            
            # 创建嵌入向量
            embeddings = self.create_embeddings_batch(texts)
            
            if len(embeddings) != len(batch):
                print(f"❌ 批次 {batch_number} 嵌入向量生成失败")
                continue
            
            # 准备Pinecone格式数据
            vectors = []
            for j, (item, embedding) in enumerate(zip(batch, embeddings)):
                vector_id = f"kb-{i+j}-{datetime.now().timestamp()}"
                
                # 构建元数据
                metadata = {
                    "id": item.get("id", ""),
                    "type": item.get("type", ""),
                    "title": item.get("title", ""),
                    "description": item.get("description", ""),
                    "severity": item.get("severity", ""),
                    "text": self.prepare_text_for_embedding(item)
                }
                
                # 添加特定类型的元数据
                if "language" in item:
                    metadata["language"] = ", ".join(item["language"])
                if "category" in item:
                    metadata["category"] = item["category"]
                if "domain" in item:
                    metadata["domain"] = item["domain"]
                
                vectors.append({
                    "id": vector_id,
                    "values": embedding,
                    "metadata": metadata
                })
            
            # 上传到Pinecone
            try:
                self.index.upsert(vectors=vectors)
                success_count += len(batch)
                print(f"✅ 批次 {batch_number} 导入成功 ({success_count}/{total_count})")
                
            except Exception as e:
                print(f"❌ 批次 {batch_number} 导入失败: {e}")
                continue
        
        print(f"🎉 导入完成！成功导入 {success_count}/{total_count} 条记录")
        return success_count > 0
    
    def verify_import(self):
        """验证导入结果"""
        try:
            # 检查索引统计信息
            stats = self.index.describe_index_stats()
            print(f"📊 索引统计:")
            print(f"   总向量数: {stats.total_vector_count}")
            print(f"   维度: {stats.dimension}")
            print(f"   指标: {stats.index_fullness}")
            
            # 测试搜索功能
            test_queries = [
                "SQL注入漏洞",
                "代码重复",
                "性能优化",
                "空值处理"
            ]
            
            print("\n🔍 测试搜索功能:")
            for query in test_queries:
                try:
                    # 模拟查询向量
                    import random
                    query_vector = [random.uniform(-1, 1) for _ in range(settings.PINECONE_DIMENSIONS)]
                    
                    results = self.index.query(
                        vector=query_vector,
                        top_k=3,
                        include_metadata=True
                    )
                    
                    matches = results.get("matches", [])
                    print(f"   查询 '{query}': 找到 {len(matches)} 个匹配")
                    
                    for match in matches[:1]:  # 显示第一个匹配
                        metadata = match.get("metadata", {})
                        print(f"     - {metadata.get('title', 'N/A')} (相似度: {match.get('score', 0):.3f})")
                        
                except Exception as e:
                    print(f"   查询 '{query}' 失败: {e}")
            
            return True
            
        except Exception as e:
            print(f"❌ 验证导入失败: {e}")
            return False
    
    def run_import(self):
        """执行完整的导入流程"""
        print("🚀 开始知识库导入流程\n")
        
        # 1. 创建索引
        if not self.create_index_if_not_exists():
            return False
        
        # 2. 加载知识库
        knowledge_base = self.load_knowledge_base()
        if not knowledge_base:
            return False
        
        # 3. 导入到Pinecone
        if not self.import_to_pinecone(knowledge_base):
            return False
        
        # 4. 验证导入
        if not self.verify_import():
            return False
        
        print("\n🎉 知识库导入流程全部完成！")
        return True


def main():
    """主函数"""
    print("📚 AI Code Review 知识库导入工具")
    print("=" * 50)
    
    # 检查配置
    if not settings.PINECONE_API_KEY:
        print("❌ 请在.env文件中设置 PINECONE_API_KEY")
        return False
    
    if not settings.PINECONE_HOST:
        print("❌ 请在.env文件中设置 PINECONE_HOST")
        return False
    
    if not os.path.exists("data/knowledge_base.json"):
        print("❌ 知识库文件不存在，请先运行: python scripts/prepare_knowledge_data.py")
        return False
    
    # 执行导入
    importer = KnowledgeBaseImporter()
    success = importer.run_import()
    
    if success:
        print("\n✅ 知识库导入成功！")
        print("📝 现在可以启动AI Code Review系统进行测试")
        print("🌐 运行: python app.py")
    else:
        print("\n❌ 知识库导入失败，请检查错误信息")
    
    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)