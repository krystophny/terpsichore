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

program vmecv92terps
    use, intrinsic :: ieee_arithmetic, only: ieee_is_finite
    use, intrinsic :: iso_fortran_env, only: dp => real64, error_unit
    implicit none

    character(len=512) :: input_path
    character(len=512) :: terps_path
    character(len=512) :: baspl_path
    character(len=256) :: io_message
    character(len=256) :: vmec_version
    character(len=256) :: mgrid_file
    integer :: input_unit
    integer :: terps_unit
    integer :: baspl_unit
    integer :: io_status
    integer :: allocation_status
    integer :: nfp
    integer :: ns
    integer :: mpol
    integer :: ntor
    integer :: mpnt
    integer :: mpntf
    integer :: iasym
    integer :: header_integer(6)
    integer :: unused_integer(4)
    integer :: surface
    integer :: mode
    integer :: coarse_mode
    integer :: matching_mode
    integer, allocatable :: ixm(:)
    integer, allocatable :: ixn(:)
    integer, allocatable :: jxm(:)
    integer, allocatable :: jxn(:)
    real(dp) :: wb
    real(dp) :: wp
    real(dp) :: gamma
    real(dp) :: ofp
    real(dp) :: helsym
    real(dp) :: rmu0
    real(dp) :: discarded(4)
    real(dp) :: xm
    real(dp) :: xn
    real(dp) :: pbc_value
    real(dp) :: ppc_value
    real(dp) :: dnc_value
    real(dp) :: sigc_value
    real(dp) :: tauc_value
    real(dp), allocatable :: rc(:, :)
    real(dp), allocatable :: zs(:, :)
    real(dp), allocatable :: xrc(:, :)
    real(dp), allocatable :: xzc(:, :)
    real(dp), allocatable :: xjc(:, :)
    real(dp), allocatable :: bcc(:, :)
    real(dp), allocatable :: aiota(:)
    real(dp), allocatable :: amass(:)
    real(dp), allocatable :: pressure(:)
    real(dp), allocatable :: phip(:)
    real(dp), allocatable :: vp(:)
    logical :: has_surface_markers
    logical :: marker_present

    call parse_arguments(input_path, terps_path, baspl_path)

    open (newunit=input_unit, file=trim(input_path), status='old', action='read', &
        iostat=io_status, iomsg=io_message)
    call require_io_success(io_status, 'opening VMEC text input', io_message)

    read (input_unit, '(a)', iostat=io_status, iomsg=io_message) vmec_version
    call require_io_success(io_status, 'reading the VMEC version', io_message)
    if (index(adjustl(vmec_version), 'VMEC VERSION') /= 1) then
        call fail('input does not start with a VMEC VERSION record')
    end if

    read (input_unit, *, iostat=io_status, iomsg=io_message) &
        wb, wp, gamma, discarded(1), discarded(2), discarded(3), discarded(4)
    call require_io_success(io_status, 'reading the VMEC scalar header', io_message)

    read (input_unit, *, iostat=io_status, iomsg=io_message) &
        nfp, ns, mpol, ntor, mpnt, mpntf, unused_integer(1), unused_integer(2), &
        iasym, unused_integer(3), unused_integer(4)
    call require_io_success(io_status, 'reading the VMEC dimension header', io_message)

    read (input_unit, *, iostat=io_status, iomsg=io_message) header_integer
    call require_io_success(io_status, 'reading the VMEC flag header', io_message)
    read (input_unit, '(a)', iostat=io_status, iomsg=io_message) mgrid_file
    call require_io_success(io_status, 'reading the VMEC mgrid record', io_message)

    call validate_header()
    ofp = 1.0_dp / real(nfp, dp)
    helsym = 0.0_dp
    rmu0 = 16.0_dp * atan(1.0_dp) * 1.0e-7_dp

    allocate (ixm(mpntf), ixn(mpntf), jxm(mpnt), jxn(mpnt), &
        rc(mpnt, ns), zs(mpnt, ns), xrc(mpntf, ns), xzc(mpntf, ns), &
        xjc(mpntf, ns), bcc(mpntf, ns), aiota(ns), amass(ns), &
        pressure(ns), phip(ns), vp(ns), stat=allocation_status, &
        errmsg=io_message)
    if (allocation_status /= 0) then
        call fail('allocating converter arrays: '//trim(io_message))
    end if
    xrc = 0.0_dp
    xzc = 0.0_dp

    do surface = 1, ns
        call consume_surface_marker(surface, marker_present)
        if (surface == 1) then
            has_surface_markers = marker_present
        else if (marker_present .neqv. has_surface_markers) then
            call fail('inconsistent presence of VMEC JS: surface markers')
        end if

        do mode = 1, mpnt
            if (surface == 1) then
                read (input_unit, *, iostat=io_status, iomsg=io_message) &
                    jxm(mode), jxn(mode)
                call require_io_success(io_status, 'reading a coarse mode index', &
                    io_message)
            end if
            read (input_unit, *, iostat=io_status, iomsg=io_message) &
                rc(mode, surface), zs(mode, surface), discarded(1)
            call require_io_success(io_status, 'reading coarse geometry coefficients', &
                io_message)
        end do

        do mode = 1, mpntf
            if (surface == 1) then
                read (input_unit, *, iostat=io_status, iomsg=io_message) &
                    ixm(mode), ixn(mode)
                call require_io_success(io_status, 'reading a fine mode index', &
                    io_message)
            end if
            read (input_unit, *, iostat=io_status, iomsg=io_message) &
                bcc(mode, surface), xjc(mode, surface), discarded(1), discarded(2), &
                discarded(3), discarded(1), discarded(2)
            call require_io_success(io_status, 'reading fine geometry coefficients', &
                io_message)
        end do
    end do

    read (input_unit, *, iostat=io_status, iomsg=io_message) &
        (discarded(1), discarded(2), discarded(3), discarded(1), discarded(2), &
        discarded(3), surface=1, ns)
    call require_io_success(io_status, 'reading full-mesh radial arrays', io_message)
    read (input_unit, *, iostat=io_status, iomsg=io_message) &
        (aiota(surface), amass(surface), pressure(surface), discarded(1), &
        phip(surface), discarded(2), discarded(3), vp(surface), discarded(1), &
        discarded(2), surface=2, ns)
    call require_io_success(io_status, 'reading half-mesh radial arrays', io_message)

    close (input_unit, iostat=io_status, iomsg=io_message)
    call require_io_success(io_status, 'closing VMEC text input', io_message)

    aiota(1) = 0.0_dp
    amass(1) = 0.0_dp
    pressure(1) = 0.0_dp
    phip(1) = 0.0_dp
    vp(1) = 0.0_dp

    call validate_modes_and_map_geometry()

    open (newunit=terps_unit, file=trim(terps_path), status='replace', &
        action='write', iostat=io_status, iomsg=io_message)
    call require_io_success(io_status, 'opening TERPSICHORE output', io_message)
    open (newunit=baspl_unit, file=trim(baspl_path), status='replace', &
        action='write', iostat=io_status, iomsg=io_message)
    call require_io_success(io_status, 'opening BASPL output', io_message)

    write (terps_unit, 840, iostat=io_status, iomsg=io_message) &
        wb, gamma, ofp, helsym, mpntf, ns, mpol, ntor, mpnt, 1, &
        header_integer(6), header_integer(2), 0
    call require_io_success(io_status, 'writing the TERPSICHORE header', io_message)

    write (baspl_unit, 711, iostat=io_status, iomsg=io_message) &
        nfp, mpntf, ns
    call require_io_success(io_status, 'writing the BASPL header', io_message)

    do surface = 1, ns
        do mode = 1, mpntf
            xm = real(ixm(mode), dp)
            xn = real(ixn(mode), dp)
            pbc_value = 0.0_dp
            ppc_value = 0.0_dp
            dnc_value = 0.0_dp
            sigc_value = 0.0_dp
            tauc_value = 0.0_dp
            if (ixm(mode) == 0 .and. ixn(mode) == 0) then
                pbc_value = -phip(surface)
                ppc_value = rmu0 * pressure(surface)
                dnc_value = aiota(surface)
                sigc_value = 1.0_dp
                tauc_value = 1.0_dp
            end if

            write (terps_unit, 850, iostat=io_status, &
                iomsg=io_message) xm, xn, xrc(mode, surface), &
                xzc(mode, surface), xjc(mode, surface)
            call require_io_success(io_status, 'writing TERPSICHORE geometry', &
                io_message)
            write (terps_unit, 850, iostat=io_status, &
                iomsg=io_message) sigc_value, tauc_value, 0.0_dp, 0.0_dp
            call require_io_success(io_status, 'writing TERPSICHORE coefficients', &
                io_message)

            write (baspl_unit, 850, iostat=io_status, &
                iomsg=io_message) xm, xn, xrc(mode, surface), &
                xzc(mode, surface), bcc(mode, surface)
            call require_io_success(io_status, 'writing BASPL geometry', io_message)
            write (baspl_unit, 850, iostat=io_status, &
                iomsg=io_message) pbc_value, ppc_value, dnc_value
            call require_io_success(io_status, 'writing BASPL coefficients', io_message)
        end do
    end do

    write (terps_unit, 850, iostat=io_status, iomsg=io_message) &
        (aiota(surface), amass(surface), pressure(surface) * rmu0, -phip(surface), &
        vp(surface), surface=1, ns)
    call require_io_success(io_status, 'writing TERPSICHORE radial profiles', io_message)

    close (terps_unit, iostat=io_status, iomsg=io_message)
    call require_io_success(io_status, 'closing TERPSICHORE output', io_message)
    close (baspl_unit, iostat=io_status, iomsg=io_message)
    call require_io_success(io_status, 'closing BASPL output', io_message)

    840 format(1x, 1pe22.12, 1x, 1p3e12.5, 8i4, i1)
    850 format(1x, 1p5e22.14)
    711 format(3i6)

contains

    subroutine parse_arguments(input_name, terps_name, baspl_name)
        character(len=*), intent(out) :: input_name
        character(len=*), intent(out) :: terps_name
        character(len=*), intent(out) :: baspl_name
        integer :: argument_count

        argument_count = command_argument_count()
        if (argument_count > 3) then
            call fail('usage: vmecv92terps [VMEC_TEXT [FORT18 [BASPL]]]')
        end if

        input_name = 'fort.8'
        terps_name = 'fort.18'
        baspl_name = 'fort.73'
        if (argument_count >= 1) call get_command_argument(1, input_name)
        if (argument_count >= 2) call get_command_argument(2, terps_name)
        if (argument_count >= 3) call get_command_argument(3, baspl_name)

        if (len_trim(input_name) == 0) call fail('VMEC input path must not be empty')
        if (len_trim(terps_name) == 0) call fail('TERPSICHORE output path is empty')
        if (len_trim(baspl_name) == 0) call fail('BASPL output path is empty')
        if (trim(input_name) == trim(terps_name)) then
            call fail('VMEC input and TERPSICHORE output paths must differ')
        end if
        if (trim(input_name) == trim(baspl_name)) then
            call fail('VMEC input and BASPL output paths must differ')
        end if
        if (trim(terps_name) == trim(baspl_name)) then
            call fail('TERPSICHORE and BASPL output paths must differ')
        end if
    end subroutine parse_arguments

    subroutine validate_header()
        if (nfp <= 0) call fail('NFP must be positive')
        if (ns < 2) call fail('NS must be at least 2')
        if (mpol <= 0) call fail('MPOL must be positive')
        if (ntor < 0) call fail('NTOR must not be negative')
        if (mpnt <= 0) call fail('coarse mode count MPNT must be positive')
        if (mpntf <= 0) call fail('fine mode count MPNTF must be positive')
        if (iasym /= 0) then
            call fail('asymmetric VMEC equilibria are not supported by this converter')
        end if
        if (mpntf > 9999 .or. ns > 9999 .or. mpol > 9999 .or. &
            ntor > 9999 .or. mpnt > 9999) then
            call fail('a dimension exceeds the TERPSICHORE header field width')
        end if
        if (.not. ieee_is_finite(wb) .or. .not. ieee_is_finite(wp) .or. &
            .not. ieee_is_finite(gamma)) then
            call fail('VMEC scalar header contains a non-finite value')
        end if
    end subroutine validate_header

    subroutine consume_surface_marker(expected_surface, found)
        integer, intent(in) :: expected_surface
        logical, intent(out) :: found
        character(len=512) :: record
        character(len=32) :: marker
        integer :: recorded_surface

        read (input_unit, '(a)', iostat=io_status, iomsg=io_message) record
        call require_io_success(io_status, 'reading a VMEC surface record', io_message)
        found = index(record, 'JS:') > 0
        if (.not. found) then
            backspace (input_unit, iostat=io_status, iomsg=io_message)
            call require_io_success(io_status, 'rewinding a VMEC surface record', &
                io_message)
            return
        end if

        read (record, *, iostat=io_status, iomsg=io_message) marker, recorded_surface
        call require_io_success(io_status, 'parsing a VMEC JS: surface marker', &
            io_message)
        if (trim(marker) /= 'JS:') call fail('malformed VMEC JS: surface marker')
        if (recorded_surface /= expected_surface) then
            call fail('VMEC JS: surface markers are out of sequence')
        end if
    end subroutine consume_surface_marker

    subroutine validate_modes_and_map_geometry()
        do mode = 1, mpnt
            do coarse_mode = mode + 1, mpnt
                if (jxm(mode) == jxm(coarse_mode) .and. &
                    jxn(mode) == jxn(coarse_mode)) then
                    call fail('duplicate mode in the coarse VMEC spectrum')
                end if
            end do
        end do
        do mode = 1, mpntf
            do coarse_mode = mode + 1, mpntf
                if (ixm(mode) == ixm(coarse_mode) .and. &
                    ixn(mode) == ixn(coarse_mode)) then
                    call fail('duplicate mode in the fine VMEC spectrum')
                end if
            end do
        end do

        do coarse_mode = 1, mpnt
            matching_mode = 0
            do mode = 1, mpntf
                if (ixm(mode) == jxm(coarse_mode) .and. &
                    ixn(mode) == jxn(coarse_mode)) then
                    matching_mode = mode
                    exit
                end if
            end do
            if (matching_mode == 0) then
                call fail('fine VMEC spectrum does not contain every coarse mode')
            end if
            do surface = 1, ns
                xrc(matching_mode, surface) = rc(coarse_mode, surface)
                xzc(matching_mode, surface) = zs(coarse_mode, surface)
            end do
        end do
    end subroutine validate_modes_and_map_geometry

    subroutine require_io_success(status, operation, message)
        integer, intent(in) :: status
        character(len=*), intent(in) :: operation
        character(len=*), intent(in) :: message

        if (status /= 0) call fail(trim(operation)//': '//trim(message))
    end subroutine require_io_success

    subroutine fail(message)
        character(len=*), intent(in) :: message

        write (error_unit, '(a)') 'vmecv92terps: error: '//trim(message)
        error stop 1
    end subroutine fail

end program vmecv92terps
