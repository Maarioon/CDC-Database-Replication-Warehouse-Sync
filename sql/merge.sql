-- Iceberg / Redshift style merge of a staged change batch (latest change per key by lsn)
MERGE INTO dw.customers t
USING (
  SELECT * FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY id ORDER BY lsn DESC) rn FROM staging.customers_changes
  ) WHERE rn = 1
) s
ON t.id = s.id
WHEN MATCHED AND s.op = 'd' THEN DELETE
WHEN MATCHED AND s.lsn > t.lsn THEN UPDATE SET name = s.name, lsn = s.lsn
WHEN NOT MATCHED AND s.op <> 'd' THEN INSERT (id, name, lsn) VALUES (s.id, s.name, s.lsn);
