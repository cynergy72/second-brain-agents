-- Second Brain schema (Teradata 20). Database: Mybrain
-- Statements are split on ';' by init_db.py. "table already exists" (3803) is ignored.

CREATE MULTISET TABLE SB_DocumentCategory (
    CategoryId       INTEGER GENERATED ALWAYS AS IDENTITY,
    CategoryName     VARCHAR(200)  CHARACTER SET UNICODE NOT NULL,
    ParentCategoryId INTEGER,
    Description      VARCHAR(1000) CHARACTER SET UNICODE,
    IsActive         BYTEINT DEFAULT 1
) PRIMARY INDEX (CategoryId);

CREATE MULTISET TABLE SB_IngestionFile (
    FileId           BIGINT GENERATED ALWAYS AS IDENTITY,
    OriginalFileName VARCHAR(500)  CHARACTER SET UNICODE,
    FilePath         VARCHAR(1000) CHARACTER SET UNICODE,
    FileHash         VARCHAR(128)  CHARACTER SET UNICODE,
    FileExtension    VARCHAR(20)   CHARACTER SET UNICODE,
    FileSizeBytes    BIGINT,
    WatchDirectory   VARCHAR(1000) CHARACTER SET UNICODE,
    IngestionStatus  VARCHAR(30)   CHARACTER SET UNICODE,
    DetectedAt       TIMESTAMP(6),
    StartedAt        TIMESTAMP(6),
    CompletedAt      TIMESTAMP(6),
    ErrorMessage     VARCHAR(4000) CHARACTER SET UNICODE
) PRIMARY INDEX (FileId);

CREATE MULTISET TABLE SB_IngestionLog (
    LogId      BIGINT GENERATED ALWAYS AS IDENTITY,
    FileId     BIGINT,
    StepName   VARCHAR(100)  CHARACTER SET UNICODE,
    StepStatus VARCHAR(30)   CHARACTER SET UNICODE,
    LogMessage VARCHAR(4000) CHARACTER SET UNICODE,
    CreatedAt  TIMESTAMP(6)
) PRIMARY INDEX (FileId);

CREATE MULTISET TABLE SB_Project (
    ProjectId    BIGINT GENERATED ALWAYS AS IDENTITY,
    ProjectName  VARCHAR(300)  CHARACTER SET UNICODE,
    Customer     VARCHAR(300)  CHARACTER SET UNICODE,
    Status       VARCHAR(30)   CHARACTER SET UNICODE,
    Description  VARCHAR(4000) CHARACTER SET UNICODE,
    FolderName   VARCHAR(300)  CHARACTER SET UNICODE,
    Color        VARCHAR(20)   CHARACTER SET UNICODE,
    CreatedAt    TIMESTAMP(6),
    UpdatedAt    TIMESTAMP(6)
) PRIMARY INDEX (ProjectId);

CREATE MULTISET TABLE SB_Document (
    DocumentId   BIGINT GENERATED ALWAYS AS IDENTITY,
    FileId       BIGINT,
    DocTitle     VARCHAR(500)  CHARACTER SET UNICODE,
    Category     VARCHAR(200)  CHARACTER SET UNICODE,
    SubCategory  VARCHAR(200)  CHARACTER SET UNICODE,
    DocSummary   VARCHAR(4000) CHARACTER SET UNICODE,
    Keywords     VARCHAR(2000) CHARACTER SET UNICODE,   -- JSON array
    Entities     VARCHAR(2000) CHARACTER SET UNICODE,   -- JSON array
    DocumentType VARCHAR(100)  CHARACTER SET UNICODE,
    Importance   INTEGER,
    DocLanguage  VARCHAR(20)   CHARACTER SET UNICODE,
    Status       VARCHAR(30)   CHARACTER SET UNICODE,
    ChunkCount   INTEGER,
    StoredPath   VARCHAR(1000) CHARACTER SET UNICODE,
    ProjectId    BIGINT,
    CreatedAt    TIMESTAMP(6)
) PRIMARY INDEX (DocumentId);

CREATE MULTISET TABLE SB_DocumentChunk (
    ChunkId    BIGINT GENERATED ALWAYS AS IDENTITY,
    DocumentId BIGINT,
    FileId     BIGINT,
    ChunkIndex INTEGER,
    ChunkText  CLOB CHARACTER SET UNICODE,
    Embedding  CLOB CHARACTER SET LATIN,   -- JSON array of floats
    TokenCount INTEGER,
    CreatedAt  TIMESTAMP(6)
) PRIMARY INDEX (DocumentId);

CREATE MULTISET TABLE SB_Note (
    NoteId           BIGINT GENERATED ALWAYS AS IDENTITY,
    NoteTitle        VARCHAR(500)  CHARACTER SET UNICODE NOT NULL,
    NoteBody         CLOB CHARACTER SET UNICODE,
    NoteSummary      VARCHAR(4000) CHARACTER SET UNICODE,
    NoteKeywords     VARCHAR(2000) CHARACTER SET UNICODE,
    ProjectId        BIGINT,
    SourceDocumentId BIGINT,
    NoteStatus       VARCHAR(30)   CHARACTER SET UNICODE DEFAULT 'active',
    CreatedAt        TIMESTAMP(6),
    UpdatedAt        TIMESTAMP(6)
) PRIMARY INDEX (NoteId);

CREATE MULTISET TABLE SB_KnowledgeLink (
    LinkId     BIGINT GENERATED ALWAYS AS IDENTITY,
    FromType   VARCHAR(30)   CHARACTER SET UNICODE NOT NULL,
    FromId     BIGINT NOT NULL,
    ToType     VARCHAR(30)   CHARACTER SET UNICODE NOT NULL,
    ToId       BIGINT NOT NULL,
    LinkRelation VARCHAR(100)  CHARACTER SET UNICODE,
    LinkWeight   FLOAT,
    CreatedAt  TIMESTAMP(6)
) PRIMARY INDEX (FromType, FromId);

CREATE MULTISET TABLE SB_LinkSuggestion (
    SuggestionId      BIGINT GENERATED ALWAYS AS IDENTITY,
    FromType          VARCHAR(30)   CHARACTER SET UNICODE NOT NULL,
    FromId            BIGINT NOT NULL,
    ToType            VARCHAR(30)   CHARACTER SET UNICODE NOT NULL,
    ToId              BIGINT NOT NULL,
    SuggestedRelation VARCHAR(100)  CHARACTER SET UNICODE,
    Reason            VARCHAR(2000) CHARACTER SET UNICODE,
    Evidence          VARCHAR(2000) CHARACTER SET UNICODE,
    Confidence        FLOAT,
    SuggestionStatus  VARCHAR(30)   CHARACTER SET UNICODE,
    CreatedAt         TIMESTAMP(6),
    UpdatedAt         TIMESTAMP(6)
) PRIMARY INDEX (FromType, FromId);

CREATE MULTISET TABLE SB_Conversation (
    ConversationId BIGINT GENERATED ALWAYS AS IDENTITY,
    ConversationTitle VARCHAR(500)  CHARACTER SET UNICODE,
    ProjectId      BIGINT,
    ConversationCategory VARCHAR(200)  CHARACTER SET UNICODE,
    CreatedAt      TIMESTAMP(6),
    UpdatedAt      TIMESTAMP(6)
) PRIMARY INDEX (ConversationId);

CREATE MULTISET TABLE SB_ConversationTurn (
    TurnId         BIGINT GENERATED ALWAYS AS IDENTITY,
    ConversationId BIGINT,
    TurnRole       VARCHAR(30) CHARACTER SET UNICODE,
    MessageText    CLOB CHARACTER SET UNICODE,
    SourceJson     CLOB CHARACTER SET UNICODE,
    CreatedAt      TIMESTAMP(6)
) PRIMARY INDEX (ConversationId);

CREATE MULTISET TABLE SB_KnowledgeItem (
    ItemId       BIGINT GENERATED ALWAYS AS IDENTITY,
    ItemType     VARCHAR(30)   CHARACTER SET UNICODE NOT NULL,
    ItemTitle    VARCHAR(500)  CHARACTER SET UNICODE NOT NULL,
    ItemDescription VARCHAR(4000) CHARACTER SET UNICODE,
    ItemStatus   VARCHAR(30)   CHARACTER SET UNICODE,
    ItemPriority INTEGER,
    ItemOwner    VARCHAR(200)  CHARACTER SET UNICODE,
    ItemDueDate  DATE,
    ProjectId    BIGINT,
    DocumentId   BIGINT,
    NoteId       BIGINT,
    ItemEvidence VARCHAR(4000) CHARACTER SET UNICODE,
    CreatedAt    TIMESTAMP(6),
    UpdatedAt    TIMESTAMP(6)
) PRIMARY INDEX (ItemType, ProjectId);
