      *================================================================*
      * LOAN.CPY - Loan master record layout                           *
      * Used by: LOANPROC, LOANRATE, LOANPYMT                          *
      * Referenced by: banking-java-gateway LoanCobolAdapter           *
      *   LOAN-ID             -> loanId            (PIC 9(12) = 12)    *
      *   LOAN-ACCOUNT-NUMBER -> accountNumber     (PIC 9(10) = 10)    *
      *   PRINCIPAL-AMOUNT    -> principalAmount   (PIC S9(11)V99)     *
      *   INTEREST-RATE       -> interestRate      (PIC 9(3)V99)       *
      *   LOAN-TERM-MONTHS    -> termMonths        (PIC 9(4) = 4)      *
      *   OUTSTANDING-BALANCE -> outstandingBalance (PIC S9(11)V99)    *
      *================================================================*
       01  LOAN-RECORD.
           05  LOAN-ID                  PIC 9(12).
           05  LOAN-ACCOUNT-NUMBER      PIC 9(10).
           05  LOAN-TYPE                PIC X(4).
               88  PERSONAL-LOAN        VALUE 'PERS'.
               88  MORTGAGE-LOAN        VALUE 'MORT'.
               88  AUTO-LOAN            VALUE 'AUTO'.
           05  PRINCIPAL-AMOUNT         PIC S9(11)V99.
           05  INTEREST-RATE            PIC 9(3)V99.
           05  LOAN-TERM-MONTHS         PIC 9(4).
           05  MONTHLY-PAYMENT          PIC S9(9)V99.
           05  OUTSTANDING-BALANCE      PIC S9(11)V99.
           05  LOAN-STATUS              PIC X(1).
               88  ACTIVE-LOAN          VALUE 'A'.
               88  PAID-OFF             VALUE 'P'.
               88  DEFAULTED            VALUE 'D'.
           05  ORIGINATION-DATE         PIC 9(8).
           05  MATURITY-DATE            PIC 9(8).
           05  FILLER                   PIC X(2).
