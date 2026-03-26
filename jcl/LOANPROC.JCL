//LOANPROC JOB (ACCT001),'LOAN PROCESSOR',
//            CLASS=A,MSGCLASS=X,MSGLEVEL=(1,1),
//            NOTIFY=&SYSUID
//*================================================================*
//* LOANPROC - Loan Application Processing Job                     *
//* Reads loan applications, validates credit, calculates payments, *
//* writes approved loans to master file and results to output.     *
//*================================================================*
//*
//STEP01   EXEC PGM=LOANPROC
//STEPLIB  DD   DSN=LOAN.PROD.LOADLIB,DISP=SHR
//*
//LOANINP  DD   DSN=LOAN.PROD.INPUT,
//         DISP=SHR
//*
//LOANMST  DD   DSN=LOAN.PROD.MASTER,
//         DISP=MOD,
//         DCB=(RECFM=FB,LRECL=94,BLKSIZE=9400)
//*
//LOANOUT  DD   DSN=LOAN.PROD.OUTPUT,
//         DISP=(NEW,CATLG,DELETE),
//         SPACE=(TRK,(5,5),RLSE),
//         DCB=(RECFM=FB,LRECL=80,BLKSIZE=8000)
//*
//SYSOUT   DD   SYSOUT=*
//SYSPRINT DD   SYSOUT=*
//*
