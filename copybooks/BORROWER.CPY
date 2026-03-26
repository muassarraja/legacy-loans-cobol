       01  BORROWER-RECORD.
           05  BORROWER-ID              PIC 9(10).
           05  BORROWER-NAME            PIC X(40).
           05  BORROWER-SSN             PIC X(11).
           05  CREDIT-SCORE             PIC 9(4).
           05  ANNUAL-INCOME            PIC S9(11)V99.
           05  EMPLOYMENT-STATUS        PIC X(1).
               88  EMPLOYED             VALUE 'E'.
               88  SELF-EMPLOYED        VALUE 'S'.
               88  UNEMPLOYED           VALUE 'U'.
               88  RETIRED              VALUE 'R'.
           05  FILLER                   PIC X(13).
