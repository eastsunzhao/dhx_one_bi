# -*- coding: utf-8 -*-
from src.util.unify_process_util import UnifyProcessUtil

if __name__ == '__main__':
    # 生成带盐的SHA-256摘要
    data = "sensitive_data"
    digest, salt = UnifyProcessUtil.sha256_with_salt(data)
    print(f"Digest: {digest}")
    print(f"Salt: {salt}")

    # 验证数据
    is_valid = UnifyProcessUtil.verify_sha256_with_salt(data, salt, digest)
    print(f"Verification: {is_valid}")
