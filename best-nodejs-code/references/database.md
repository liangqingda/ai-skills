# 数据库

- 参数化查询值。动态列名和排序方向通过固定映射选择，禁止直接拼接用户输入。
- 用唯一、外键和检查约束保护数据完整性。先查询再写入不能替代数据库约束。
- 将必须共同成功的写入放在同一事务和连接中。失败回滚并在 finally 释放连接，保留原始错误。
- 并发扣库存使用带库存条件的原子更新并检查影响行数，失败时回滚整个订单。多行操作注意锁顺序和死锁。
- 根据冲突模式选择行锁、版本号或原子更新。重试死锁或序列化失败时限制次数，确保事务可安全重试。
- 幂等写入使用持久化幂等键和唯一约束，定义重复请求与不同载荷冲突的处理。
- 使用索引和执行计划验证热点查询。检查 N+1、无界结果和大偏移分页。
- 数据库变更使用版本化迁移。评估锁表、存量回填、发布顺序和恢复方案。
- 按实例数量与数据库连接预算设置连接池上限、获取连接超时和查询超时。

## 示例：事务内条件扣减

假设 `products.id` 为主键，`stock` 为非负整数，数量已经过正整数及范围校验。订单与扣减应使用同一事务。

```typescript
import type { PoolClient } from 'pg';

async function deductStock(client: PoolClient, id: string, quantity: number) {
  const result = await client.query(
    'UPDATE products SET stock = stock - $1 WHERE id = $2 AND stock >= $1',
    [quantity, id],
  );
  if (result.rowCount !== 1) {
    throw new Error('商品不存在或库存不足');
  }
}
```

调用方负责事务的开始、提交、失败回滚和连接释放。多项扣减失败时应回滚全部写入。
