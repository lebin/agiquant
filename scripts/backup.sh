#!/bin/bash
BACKUP_DIR="backups/$(date +%Y%m%d)"
mkdir -p $BACKUP_DIR
cp data/trading.db $BACKUP_DIR/
echo "✅ 备份完成: $BACKUP_DIR"
