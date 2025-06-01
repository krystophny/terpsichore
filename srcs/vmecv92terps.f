! Copyright 2025 SPC-EPFL
!
! Licensed under the Apache License, Version 2.0 (the "License");
! you may not use this file except in compliance with the License.
! You may obtain a copy of the License at
!
!     http://www.apache.org/licenses/LICENSE-2.0
!
! Unless required by applicable law or agreed to in writing, software
! distributed under the License is distributed on an "AS IS" BASIS,
! WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
! See the License for the specific language governing permissions and
! limitations under the License.
!----------------------------------------------------------------------
        PROGRAM VMECV92TERPS
C
!..  INTERPOLATES OUTPUT FROM VMEC UNIT=8 TO DIFFERENT RADIAL MESH SIZE
!..  USING A SPLINE FIT AND PREPARES TERPSICHORE INPUT IN UNIT=18
!..  VERSION ADAPTED FOR 'ANIMEC'
!
!      integer, parameter :: rprec = SELECTED_REAL_KIND(12,100)
!      integer, parameter :: dp = rprec
!      integer, parameter ::  NRHO=999, MNMAX=501    !399
      INTEGER, PARAMETER :: IBASPL=73
C
C.. Local Scalars ..
      character(30) :: vmver
      character(60) :: mgrid_file
      INTEGER :: NS
      INTEGER :: MPNT
      INTEGER :: MPNTF
      integer :: nfp, mpol, ntor, kpres
     &          ,it1, it2, it3, it4, it5, l
     &          ,J  , MN , i, iasym,   js,  MN0
      real ::    wb, wp, gamma, ofp, helsym, xm, xn, rmu0, fourpi
     &          ,pt1, pt2, pt3
C
      INTEGER, DIMENSION(:), allocatable   :: IXM, IXN
      INTEGER, DIMENSION(:), allocatable   :: JXM, JXN
      real, DIMENSION (:), allocatable   :: VP ,aiota ,amass ,pres ,PHIP
      real, DIMENSION (:,:), allocatable ::  RC , ZS
      real, DIMENSION (:,:), allocatable  :: XRC ,XZC ,XJC ,BCC
      real, DIMENSION(:,:),allocatable ::pbc,ppc,dnc,pbpc,pppc,sigc,tauc
!
C..   Intrinsic Functions ..
      intrinsic  ATAN
!
!        VOLI=0.
        fourpi = 16 * ATAN(1.0)
        rmu0 = fourpi * 1.0e-7
        GAMMA =0
        OFP=0
        MPNT=0
!        NRHO=0
        MPOL=0
        NTOR=0
!        NTOR0=0
!        MN0=0
!        NIT=0
!        IFSQ=0
        helsym = 0
        kpres = 0
!        ns = NRHO
        MN0 = 1
        REWIND 8
CPKM------------------------------------------------------------------
!        read (8,*) vmver, vmvern
        read (8,*)
        read (8,*) wb, wp, gamma, it1, pt2, pt3 ,pt1
!        read (8,*) wb, wp, gamma
!        read (8,*) it1, pt2, pt3
!        read (8,*) pt1
        read (8,*) nfp, ns, mpol, ntor, mpnt, mpntf,  it2, it3, iasym
     &            ,it4, it5
!        read (8,*) nfp, ns, mpol, ntor, mpnt, mpntf
!        read (8,*) it2, it3, iasym, it4, it5
        read (8,*) it1, it2, it3 , it4, it5, it1
	        read (8,'(a)') mgrid_file
!        if (ns .gt. NRHO) then
!        print *, '  DIMENSIONS ARE INCORRECT'
!        print *, '  INCREASE NRHO TO: ',ns
!        stop
!        endif
!        if (mpntf .gt. MNMAX) then
!        print *, '  DIMENSIONS ARE INCORRECT'
!        print *, '  INCREASE MNMAX TO: ',mpntf
!        stop
!        endif
!        READ (8)     GAM,NFP,NRHO,MPOL,NTOR,MPNT,IA,IB
        ofp  = 1./REAL(NFP)
!        NPERIODS = NFP
CPKME-----------------------------------------------------------------
!     DYNAMICALLY ALLOCATE ARRAYS
      allocate (ixm(mpntf),ixn(mpntf) ,jxm(mpnt),jxn(mpnt), stat=ierr10)
      allocate (  RC(mpnt ,ns) , ZS(mpnt ,ns), stat=ierr1)
      allocate ( XRC(mpntf,ns), XZC(mpntf,ns), stat=ierr2)
      allocate ( XJC(mpntf,ns), BCC(mpntf,ns), stat=ierr3)
      allocate ( PBC(mpntf,ns), PPC(mpntf,ns), stat=ierr4)
      allocate ( DNC(mpntf,ns),PBPC(mpntf,ns), stat=ierr5)
      allocate ( DNC(mpntf,ns),PBPC(mpntf,ns), stat=ierr6)
      allocate (PPPC(mpntf,ns),SIGC(mpntf,ns),TAUC(mpntf,ns),stat=ierr7)
      allocate (aiota(ns),amass(ns),pres(ns),PHIP(ns),VP(ns),stat=ierr8)
CPKME-----------------------------------------------------------------
        WRITE(18,840)WB,GAMMA,ofp,helsym,mpntf,NS,MPOL,
     &                   NTOR,MPNT,1,IT1,IT2,kpres
 840        FORMAT(1x,1pe22.12,1x,1p3e12.5,8i4,i1)
c
  720 format(2i12)
  730 format(3d24.15)
      DO 30 J=1,ns
!.. READ IN GEOMETRY FROM VMEC
        read (8,*)
           DO 12 MN=1,MNPTF
              XRC(mn,j)=0.         !INITIALISE
              XZC(mn,j)=0.         !INITIALISE
              BCC(mn,j)=0.         !INITIALISE
              XJC(mn,j)=0.         !INITIALISE
 12        END DO
           DO 15 MN=1,MPNT
             if (j .eq. 1)             READ(8,*)  jxm(mn), jxn(mn)
             READ(8,*) RC(mn,j), ZS(mn,j), PT1
  15       END DO
           DO 18 MN=1,MPNTF
	   IF (j .eq. 1) THEN
	     READ(8,*)  ixm(mn), ixn(mn)
               if(ixm(mn)==0 .and. ixn(mn)==0)MN0=mn   !DETERMINE INDEX FOR m=0,n=0
           END IF
           READ(8,*) BCC(mn,j), XJC(mn,j), PT2, PT3, PT1, PT2, PT3
!           READ(8,*) BCC(mn,j), XJC(mn,j), PT2
!           READ(8,*) PT3, PT1, PT2
!           READ(8,*) PT3
!     &	        ,PBC(mn,j), PPC(mn,j), DNC(mn,j), PBPC(mn,j), PPPC(mn,j),
!     &          SIGC(mn,j), TAUC(mn,j)
!             WRITE(18,850)XM(mn), XN(mn) , XRC, XZC, XJC
! TRANSFER THE AMPLITUDES OF R AND Z FROM THE COARSE TO THE FINE FOURIER SPECTRUM
         if (mpntf .NE. mpnt) then
           DO 16 l=1,MPNT
              if (ixm(mn)==jxm(l) .and. ixn(mn)==jxn(l)) THEN
                 XRC(mn,j)=RC(l,j)
                 XZC(mn,j)=ZS(l,j)
              end if
 16        end do
         end if
 18     END DO
 30    END DO
CPKM--------------------------------------------------------------------
        READ(8,*)(PT1, PT2, PT3, PT1, PT2, PT3, j=1,ns)
	READ(8,*)(aiota(j), amass(j), pres(j), PT1, phip(j), PT2, PT3,
     1            vp(j), PT1, PT2, j=2,ns)
        aiota(1) = 0.
        pres(1)  = 0.
       amass(1)  = 0.
       phip(1)   = 0.
       vp(1)     = 0.
!.. PRINT GEOMETRY TO UNIT 18
       WRITE(IBASPL,711) NFP, MPNTF, NS
        do 83 i=1,ns
         do 82 mn=1,mpntf
            xm=real(ixm(mn))
            xn=real(ixn(mn))
            DNC(mn,i)=0.0
            PBC(mn,i)=0.0
            PPC(mn,i)=0.0
            PBPC(mn,i)=0.0
            PPPC(mn,i)=0.0
            SIGC(mn,i)=0.0
            TAUC(mn,i)=0.0
            if (xm==0.0 .and. xn==0.0) then
             DNC(mn,i)=aiota(i)
             PPC(mn,i)=rmu0*pres(i)
             PBC(mn,i)=-PHIP(i)
             SIGC(mn,i)=1.0
             TAUC(mn,i)=1.0
            end if
            WRITE(18,850)XM, XN, XRC(mn,i), XZC(mn,i), XJC(mn,i)
            WRITE(18,850) SIGC(mn,i) ,TAUC(mn,i), PBPC(mn,i), PPPC(mn,i)
           WRITE(IBASPL,850)XM, XN, XRC(mn,i), XZC(mn,i), BCC(mn,i)
           WRITE(IBASPL,850)PBC(mn,i),PPC(mn,i),DNC(mn,i)
!           WRITE(73,710)XM, XN, XRC(mn,i), XZC(mn,i), XJC(mn,i),shd,shd
 82     end do
 83   end do
!.. PRINT FLUX SURFACE QUANTITIES  (in ANIMEC pres is divided by mu0 when
!.. written to wout file; the hot particle pressures and gradients are not)
       WRITE(18,850)(AIOTA(js),AMASS(js),PRES(js)*rmu0,-PHIP(js),VP(js),
     >               js=1,NS)
  850            FORMAT(1x,1p5e22.14)
!
  710            FORMAT(1x,1p7e14.6)
  711            format(3i6)
CPKME-------------------------------------------------------------------
!        RETURN
        STOP
        END PROGRAM VMECV92TERPS
!********0*********0*********0*********0*********0*********0*********0*>
