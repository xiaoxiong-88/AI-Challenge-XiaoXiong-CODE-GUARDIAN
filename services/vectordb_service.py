"""
向量数据库服务 - 用于存储和检索知识库
"""

import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any, Optional
from config.settings import settings as app_settings
from utils.logger import logger
import os

# Pinecone imports
try:
    import pinecone
    PINECONE_AVAILABLE = True
except ImportError:
    PINECONE_AVAILABLE = False
    logger.warning("Pinecone client not available. Install with: pip install pinecone-client")


class VectorDBService:
    """向量数据库服务 - 支持ChromaDB和Pinecone"""

    def __init__(self):
        self.logger = logger
        self.db_path = app_settings.VECTORDB_PATH
        self.vectordb_type = app_settings.VECTORDB_TYPE.lower()
        
        # 根据类型初始化相应的向量数据库
        if self.vectordb_type == "pinecone":
            self._init_pinecone()
        else:
            self._init_chromadb()

    def _init_chromadb(self):
        """初始化ChromaDB"""
        # 创建数据目录
        os.makedirs(self.db_path, exist_ok=True)

        try:
            # 使用新的ChromaDB API
            self.client = chromadb.PersistentClient(path=self.db_path)
            self.pinecone_client = None
            self.pinecone_index = None
            self.logger.info("ChromaDB initialized successfully with new API")
        except Exception as e:
            self.logger.error(f"Failed to initialize ChromaDB: {str(e)}")
            self.client = None

    def _init_pinecone(self):
        """初始化Pinecone"""
        if not PINECONE_AVAILABLE:
            self.logger.error("Pinecone client not available")
            return

        try:
            # 初始化Pinecone客户端
            self.pinecone_client = pinecone.Pinecone(
                api_key=app_settings.PINECONE_API_KEY,
                source_tag="code-guardian"
            )
            
            # 获取或创建索引
            index_name = app_settings.PINECONE_INDEX
            self.pinecone_index = self.pinecone_client.Index(index_name)
            
            # 验证索引配置
            index_description = self.pinecone_client.describe_index(index_name)
            self.logger.info(f"Pinecone initialized successfully. Index: {index_name}")
            self.logger.debug(f"Index config: {index_description}")
            
            self.client = None  # ChromaDB客户端不使用
            
        except Exception as e:
            self.logger.error(f"Failed to initialize Pinecone: {str(e)}")
            self.pinecone_client = None
            self.pinecone_index = None

    def create_collection(self, name: str, metadata: Optional[Dict] = None) -> bool:
        """创建集合/命名空间"""
        try:
            if self.vectordb_type == "pinecone":
                # Pinecone使用namespace而不是collection
                self.logger.info(f"Pinecone uses namespaces, collection '{name}' concept mapped to namespace")
                return True
            else:
                # ChromaDB创建collection
                if self.client:
                    self.client.create_collection(
                        name=name,
                        metadata=metadata or {"hnsw:space": "cosine"}
                    )
                    self.logger.info(f"Created collection: {name}")
                    return True
        except Exception as e:
            self.logger.error(f"Failed to create collection {name}: {str(e)}")

        return False

    def add_documents(
            self,
            collection_name: str,
            documents: List[str],
            metadatas: Optional[List[Dict]] = None,
            ids: Optional[List[str]] = None,
            embeddings: Optional[List[List[float]]] = None,
    ) -> bool:
        """添加文档到集合/命名空间"""
        try:
            if self.vectordb_type == "pinecone":
                if not self.pinecone_index:
                    return False

                # 如果没有提供embeddings，需要先生成
                if embeddings is None:
                    self.logger.error("Pinecone requires embeddings to be provided")
                    return False

                # 准备Pinecone的数据格式
                vectors = []
                for i, (doc, embedding) in enumerate(zip(documents, embeddings)):
                    vector_id = ids[i] if ids else f"doc_{i}"
                    metadata = metadatas[i] if metadatas else {}
                    metadata["text"] = doc  # 将文档文本存储在metadata中
                    
                    vectors.append({
                        "id": vector_id,
                        "values": embedding,
                        "metadata": metadata
                    })

                # 批量插入向量
                self.pinecone_index.upsert(
                    vectors=vectors,
                    namespace=collection_name
                )

                self.logger.info(f"Added {len(documents)} documents to Pinecone namespace: {collection_name}")
                return True
            else:
                # ChromaDB添加文档
                if not self.client:
                    return False

                collection = self.client.get_collection(name=collection_name)

                collection.add(
                    documents=documents,
                    metadatas=metadatas,
                    ids=ids or [f"doc_{i}" for i in range(len(documents))]
                )

                self.logger.info(f"Added {len(documents)} documents to ChromaDB collection: {collection_name}")
                return True

        except Exception as e:
            self.logger.error(f"Failed to add documents: {str(e)}")
            return False

    def query(
            self,
            collection_name: str,
            query_text: str,
            n_results: int = 5,
            query_embedding: Optional[List[float]] = None,
    ) -> Optional[Dict[str, Any]]:
        """查询相似文档"""
        try:
            if self.vectordb_type == "pinecone":
                if not self.pinecone_index:
                    return None

                if query_embedding is None:
                    self.logger.error("Pinecone requires query embedding to be provided")
                    return None

                # 查询Pinecone
                results = self.pinecone_index.query(
                    vector=query_embedding,
                    top_k=n_results,
                    namespace=collection_name,
                    include_values=True,
                    include_metadata=True
                )

                # 转换为与ChromaDB兼容的格式
                return self._convert_pinecone_to_chroma_format(results)

            else:
                # ChromaDB查询
                if not self.client:
                    return None

                collection = self.client.get_collection(name=collection_name)

                results = collection.query(
                    query_texts=[query_text],
                    n_results=n_results
                )

                return results

        except Exception as e:
            self.logger.error(f"Query failed: {str(e)}")
            return None

    def _convert_pinecone_to_chroma_format(self, pinecone_results) -> Dict[str, Any]:
        """将Pinecone查询结果转换为ChromaDB格式"""
        matches = pinecone_results.get("matches", [])
        
        documents = []
        metadatas = []
        distances = []
        ids = []

        for match in matches:
            ids.append(match["id"])
            documents.append(match["metadata"].get("text", ""))
            metadatas.append(match["metadata"])
            distances.append(match.get("score", 0))

        return {
            "ids": [ids],
            "documents": [documents],
            "metadatas": [metadatas],
            "distances": [distances]
        }

    def get_collection(self, name: str):
        """获取集合/命名空间"""
        try:
            if self.vectordb_type == "pinecone":
                # Pinecone中namespace的存在性检查
                stats = self.pinecone_index.describe_index_stats()
                namespaces = stats.get("namespaces", {})
                if name in namespaces:
                    return f"pinecone_namespace:{name}"
                return None
            else:
                # ChromaDB获取collection
                if self.client:
                    return self.client.get_collection(name=name)
        except Exception as e:
            self.logger.error(f"Failed to get collection {name}: {str(e)}")

        return None

    def delete_collection(self, name: str) -> bool:
        """删除集合/命名空间"""
        try:
            if self.vectordb_type == "pinecone":
                # Pinecone删除namespace
                if self.pinecone_index:
                    self.pinecone_index.delete(namespace=name, delete_all=True)
                    self.logger.info(f"Deleted Pinecone namespace: {name}")
                    return True
            else:
                # ChromaDB删除collection
                if self.client:
                    self.client.delete_collection(name=name)
                    self.logger.info(f"Deleted ChromaDB collection: {name}")
                    return True
        except Exception as e:
            self.logger.error(f"Failed to delete collection {name}: {str(e)}")

        return False

    def persist(self) -> bool:
        """持久化数据库"""
        try:
            if self.vectordb_type == "pinecone":
                # Pinecone是云服务，自动持久化
                self.logger.info("Pinecone is cloud-based, auto-persisted")
                return True
            else:
                # ChromaDB手动持久化
                if self.client:
                    self.client.persist()
                    self.logger.info("ChromaDB persisted")
                    return True
        except Exception as e:
            self.logger.error(f"Failed to persist VectorDB: {str(e)}")

        return False
    
    def search_knowledge(self, query_text: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """搜索知识库"""
        try:
            if self.vectordb_type == "pinecone":
                # 生成模拟查询向量
                import random
                query_embedding = [random.uniform(-1, 1) for _ in range(1024)]
                
                # 搜索Pinecone
                results = self.pinecone_index.query(
                    vector=query_embedding,
                    top_k=top_k,
                    include_metadata=True
                )
                
                # 转换结果
                matches = results.get("matches", [])
                knowledge_results = []
                
                for match in matches:
                    knowledge_results.append({
                        "id": match.get("id", ""),
                        "score": match.get("score", 0),
                        "metadata": match.get("metadata", {})
                    })
                
                return knowledge_results
            else:
                # ChromaDB搜索
                if not self.client:
                    return []
                
                # 确保知识库集合存在
                try:
                    collection = self.client.get_collection(name="knowledge_base")
                except:
                    # 如果集合不存在，创建它
                    self.create_collection("knowledge_base")
                    collection = self.client.get_collection(name="knowledge_base")
                
                # 执行搜索
                results = collection.query(
                    query_texts=[query_text],
                    n_results=top_k
                )
                
                # 转换结果
                knowledge_results = []
                if results and results.get('ids'):
                    for i in range(len(results['ids'][0])):
                        knowledge_results.append({
                            "id": results['ids'][0][i],
                            "score": 1.0 - (results['distances'][0][i] if results.get('distances') else 0),
                            "metadata": results['metadatas'][0][i] if results.get('metadatas') else {}
                        })
                
                return knowledge_results
                
        except Exception as e:
            self.logger.error(f"Knowledge search failed: {str(e)}")
            return []
    
    def test_connection(self) -> bool:
        """测试连接"""
        try:
            if self.vectordb_type == "pinecone":
                if self.pinecone_index:
                    # 测试Pinecone连接
                    stats = self.pinecone_index.describe_index_stats()
                    return stats is not None
                return False
            else:
                # 测试ChromaDB连接
                if self.client:
                    # 尝试获取或创建集合
                    try:
                        collection = self.client.get_collection(name="test_connection")
                        return True
                    except:
                        # 如果集合不存在，尝试创建
                        try:
                            self.create_collection("test_connection")
                            return True
                        except:
                            return False
                return False
        except Exception as e:
            self.logger.error(f"Connection test failed: {str(e)}")
            return False


# 全局实例
vectordb_service = VectorDBService()
