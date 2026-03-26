       IDENTIFICATION DIVISION.
       PROGRAM-ID. LOANPROC.
      *================================================================*
      * LOANPROC - Loan Application Processor                           *
      * Reads loan applications from LOAN-INPUT, validates credit       *
      * score, computes monthly payment via LOANRATE sub-logic,         *
      * writes approved loans to LOAN-MASTER and results to             *
      * LOAN-OUTPUT.                                                    *
      *================================================================*

       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT LOAN-INPUT-FILE ASSIGN TO 'LOAN-INPUT.dat'
               ORGANIZATION IS LINE SEQUENTIAL
               FILE STATUS IS WS-INPUT-STATUS.
           SELECT LOAN-MASTER-FILE ASSIGN TO 'LOAN-MASTER.dat'
               ORGANIZATION IS LINE SEQUENTIAL
               FILE STATUS IS WS-MASTER-STATUS.
           SELECT LOAN-OUTPUT-FILE ASSIGN TO 'LOAN-OUTPUT.dat'
               ORGANIZATION IS LINE SEQUENTIAL
               FILE STATUS IS WS-OUTPUT-STATUS.

       DATA DIVISION.
       FILE SECTION.
       FD  LOAN-INPUT-FILE.
       01  INPUT-FILE-RECORD           PIC X(94).

       FD  LOAN-MASTER-FILE.
       01  MASTER-FILE-RECORD          PIC X(94).

       FD  LOAN-OUTPUT-FILE.
       01  OUTPUT-FILE-RECORD          PIC X(80).

       WORKING-STORAGE SECTION.
       01  WS-INPUT-STATUS             PIC XX.
       01  WS-MASTER-STATUS            PIC XX.
       01  WS-OUTPUT-STATUS            PIC XX.

       01  WS-EOF-FLAG                 PIC X VALUE 'N'.
           88  WS-EOF                  VALUE 'Y'.

       COPY LOAN.CPY.
       COPY BORROWER.CPY.

       01  WS-MONTHLY-RATE             PIC 9(3)V9(8).
       01  WS-RATE-FACTOR              PIC 9(5)V9(8).
       01  WS-NUMERATOR                PIC S9(13)V9(8).
       01  WS-DENOMINATOR              PIC S9(13)V9(8).
       01  WS-ERROR-MSG                PIC X(80).

       01  WS-APPS-READ                PIC 9(6) VALUE ZEROS.
       01  WS-APPS-APPROVED            PIC 9(6) VALUE ZEROS.
       01  WS-APPS-REJECTED            PIC 9(6) VALUE ZEROS.

       01  WS-OUTPUT-LINE.
           05  WS-OUT-LOAN-ID          PIC 9(12).
           05  FILLER                  PIC X VALUE ' '.
           05  WS-OUT-STATUS           PIC X(10).
           05  FILLER                  PIC X VALUE ' '.
           05  WS-OUT-REASON           PIC X(40).
           05  FILLER                  PIC X VALUE ' '.
           05  WS-OUT-PAYMENT          PIC $$$,$$$,$$9.99.

       PROCEDURE DIVISION.
       0000-MAIN.
           PERFORM 0100-OPEN-FILES
           PERFORM 0200-READ-INPUT
           PERFORM UNTIL WS-EOF
               ADD 1 TO WS-APPS-READ
               PERFORM 1000-PROCESS-APPLICATION
               PERFORM 0200-READ-INPUT
           END-PERFORM
           PERFORM 0900-DISPLAY-TOTALS
           PERFORM 0950-CLOSE-FILES
           STOP RUN.

       0100-OPEN-FILES.
           OPEN INPUT  LOAN-INPUT-FILE
           OPEN EXTEND LOAN-MASTER-FILE
           OPEN OUTPUT LOAN-OUTPUT-FILE
           IF WS-INPUT-STATUS NOT = '00'
               DISPLAY 'ERROR OPENING INPUT FILE: ' WS-INPUT-STATUS
               STOP RUN
           END-IF.

       0200-READ-INPUT.
           READ LOAN-INPUT-FILE INTO LOAN-RECORD
               AT END SET WS-EOF TO TRUE
           END-READ.

       0900-DISPLAY-TOTALS.
           DISPLAY '=================================='
           DISPLAY 'LOAN PROCESSING SUMMARY'
           DISPLAY '=================================='
           DISPLAY 'APPLICATIONS READ:     ' WS-APPS-READ
           DISPLAY 'APPLICATIONS APPROVED: ' WS-APPS-APPROVED
           DISPLAY 'APPLICATIONS REJECTED: ' WS-APPS-REJECTED
           DISPLAY '=================================='.

       0950-CLOSE-FILES.
           CLOSE LOAN-INPUT-FILE
           CLOSE LOAN-MASTER-FILE
           CLOSE LOAN-OUTPUT-FILE.

       1000-PROCESS-APPLICATION.
           MOVE SPACES TO WS-ERROR-MSG
           MOVE SPACES TO WS-OUTPUT-LINE

           PERFORM 1100-VALIDATE-CREDIT
           IF WS-ERROR-MSG NOT = SPACES
               PERFORM 1500-REJECT-APPLICATION
           ELSE
               PERFORM 1200-CALCULATE-PAYMENT
               IF WS-ERROR-MSG NOT = SPACES
                   PERFORM 1500-REJECT-APPLICATION
               ELSE
                   PERFORM 1300-APPROVE-APPLICATION
               END-IF
           END-IF

           WRITE OUTPUT-FILE-RECORD FROM WS-OUTPUT-LINE.

       1100-VALIDATE-CREDIT.
           IF CREDIT-SCORE < 600
               MOVE 'CREDIT SCORE TOO LOW' TO WS-ERROR-MSG
           END-IF.

       1200-CALCULATE-PAYMENT.
           DIVIDE INTEREST-RATE BY 1200
               GIVING WS-MONTHLY-RATE
           COMPUTE WS-RATE-FACTOR =
               (1 + WS-MONTHLY-RATE) ** LOAN-TERM-MONTHS
           COMPUTE WS-NUMERATOR =
               PRINCIPAL-AMOUNT * WS-MONTHLY-RATE * WS-RATE-FACTOR
           COMPUTE WS-DENOMINATOR =
               WS-RATE-FACTOR - 1
           DIVIDE WS-NUMERATOR BY WS-DENOMINATOR
               GIVING MONTHLY-PAYMENT
               ON SIZE ERROR
                   MOVE ZEROS TO MONTHLY-PAYMENT
                   MOVE 'SIZE ERROR IN PAYMENT CALC' TO WS-ERROR-MSG
           END-DIVIDE.

       1300-APPROVE-APPLICATION.
           MOVE 'A' TO LOAN-STATUS
           WRITE MASTER-FILE-RECORD FROM LOAN-RECORD
           ADD 1 TO WS-APPS-APPROVED

           MOVE LOAN-ID TO WS-OUT-LOAN-ID
           MOVE 'APPROVED' TO WS-OUT-STATUS
           MOVE SPACES TO WS-OUT-REASON
           MOVE MONTHLY-PAYMENT TO WS-OUT-PAYMENT.

       1500-REJECT-APPLICATION.
           MOVE 'D' TO LOAN-STATUS
           ADD 1 TO WS-APPS-REJECTED

           MOVE LOAN-ID TO WS-OUT-LOAN-ID
           MOVE 'REJECTED' TO WS-OUT-STATUS
           MOVE WS-ERROR-MSG TO WS-OUT-REASON
           MOVE ZEROS TO WS-OUT-PAYMENT.
