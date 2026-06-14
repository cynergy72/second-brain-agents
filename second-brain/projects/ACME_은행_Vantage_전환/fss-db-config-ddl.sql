-- FSS core banking DDL
CREATE MULTISET TABLE FSS.AccountMaster (
    AccountId    BIGINT NOT NULL,
    CustomerId   BIGINT,
    Balance      DECIMAL(18,2),
    OpenedAt     TIMESTAMP(6)
) PRIMARY INDEX (AccountId);

REPLACE VIEW FSS.ActiveAccounts AS
SELECT AccountId, CustomerId, Balance FROM FSS.AccountMaster WHERE Balance > 0;

INSERT INTO FSS.AccountMaster (AccountId, CustomerId, Balance)
VALUES (1, 100, 5000.00);
