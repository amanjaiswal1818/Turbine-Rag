.. _api_change:

API changes between versions
============================

This page lists the main changes in the OpenFAST API (input files) between different versions.

The changes are tabulated according to the module input file, line number, and flag name.
The line number corresponds to the resulting line number after all changes are implemented.
Thus, be sure to implement each in order so that subsequent line numbers are correct.

OpenFAST v4.2.x to OpenFAST  v5.0.0
-----------------------------------

Added mass and fluid inertia loads were added to the rotor blades and tower in AeroDyn. 
This results in new columns in the AeroDyn blade input file and new columns in the 
"Tower Influence and Aerodynamics" section of the AeroDyn primary input file. Given the
addition of these loads, the Buoyancy flag was also removed, and the buoyancy, added mass,
and inertia loads can all be turned off by setting the appropriate coefficients to zero
rather than via a separate flag for each.

Superposition of wave and current velocities between InflowWind and SeaState was enabled,
which requires a "SeaState Data" section in the AeroDyn driver input file.

Changes to the OpenFAST input file support multiple rotors in one turbine. Line 16, NRotors,
is required to specify the number of rotors in the turbine. Lines 50-56 specify the 
ElastoDyn, BeamDyn, and ServoDyn input files for the second rotor; all other modules use 
the input files specified in the first section. The `MirrorRotor` line sets a flag to 
reverse the direction the rotor is spinning. The first rotor always spins in the typical direction. 
These lines are specified only if NRotors is greater than 1 and are repeated for subsequent rotors.

============================================= ======== ==================== ========================================================================================================================================================================================================
Added in OpenFAST `5.0.0`                             
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Module                                        Line     Flag Name            Example Value
============================================= ======== ==================== ========================================================================================================================================================================================================
OpenFAST                                      8        ModCoupling          3    ModCoupling  - Module coupling method (switch) {1=loose; 2=tight with fixed Jacobian updates (DT_UJac); 3=tight with automatic Jacobian updates}
OpenFAST                                      11       RhoInf               1.0  RhoInf       - Numerical damping parameter for tight coupling generalized-alpha integrator (-) [0.0 to 1.0]
OpenFAST                                      12       ConvTol              1e-4 ConvTol      - Convergence iteration error tolerance for tight coupling generalized alpha integrator (-)
OpenFAST                                      13       MaxConvIter          6    MaxConvIter  - Maximum number of convergence iterations for tight coupling generalized alpha integrator (-)
OpenFAST                                      17       NRotors              2   NRotors      - Number of rotors in turbine (-)
OpenFAST                                      20       CompSoil             0   CompSoil     - Compute soil-structural dynamics (switch) {0=None; 1=SoilDyn}
OpenFAST                                      29       MirrorRotor          F   MirrorRotor  - Flag to reverse rotor rotation direction [1 to NRotors] {F=Normal, T=Mirror}
OpenFAST                                      53       SoilFile             "SoilDyn.dat"     SoilFile        - Name of the file containing the SoilDyn input parameters (quoted string)
OpenFAST                                      54                            ---------------------- INPUT FILES Rotor 2 -------------------------------------
OpenFAST                                      55       EDFile               "ElastoDyn.dat"   EDFile          - Name of file containing ElastoDyn input parameters (quoted string)
OpenFAST                                      56       BDBldFile(1)         "BeamDyn.dat"     BDBldFile(1)    - Name of file containing BeamDyn input parameters for blade 1 (quoted string)
OpenFAST                                      57       BDBldFile(2)         "BeamDyn.dat"     BDBldFile(2)    - Name of file containing BeamDyn input parameters for blade 2 (quoted string)
OpenFAST                                      58       BDBldFile(3)         "BeamDyn.dat"     BDBldFile(3)    - Name of file containing BeamDyn input parameters for blade 3 (quoted string)
OpenFAST                                      59       ServoFile            "ServoDyn_R2.dat" ServoFile       - Name of file containing control and electrical-drive input parameters (quoted string)
AeroDyn blade file                                     t_c                  0.8651      [additional column in *Blade Properties* table]
AeroDyn blade file                                     BlCpn                1.0         [additional column in *Blade Properties* table]
AeroDyn blade file                                     BlCpt                1.0         [additional column in *Blade Properties* table]
AeroDyn blade file                                     BlCan                6.8459E+00  [additional column in *Blade Properties* table]
AeroDyn blade file                                     BlCat                5.4605E-01  [additional column in *Blade Properties* table]
AeroDyn blade file                                     BlCam                5.5180E-02  [additional column in *Blade Properties* table]
AeroDyn driver                                23                            ----- SeaState Data [used only when MHK = 1 or 2] ---------------------------------------
AeroDyn driver                                24       CompSeaSt            1     CompSeaSt     - Compute wave velocities (switch) {0=No Waves; 1=SeaState}
AeroDyn driver                                25       SeaStFile            "MHK_RM1_Fixed_SeaState.dat"     SeaStFile     - Name of the SeaState input file [used only when CompSeaSt=1]
AeroDyn                                       \*       TwrCp                1.0         [additional column in *Tower Influence and Aerodynamics* table]
AeroDyn                                       \*       TwrCa                1.0         [additional column in *Tower Influence and Aerodynamics* table]
SeaState                                      18       WvCrntMod            0     WvCrntMod     - Combined wave-current modeling option {0: simple superposition, 1: include Doppler effect, 2: include both Doppler effect and wave amplitude/spectrum scaling} (switch)
ElastoDyn                                     11       PitchDOF             False         PitchDOF    - Blade pitch DOF (flag)
ElastoDyn                                     70       PtfmRefxt            0             PtfmRefxt   - Downwind distance from the ground level [onshore], MSL [offshore wind or floating MHK], or seabed [fixed MHK] to the platform reference point (meters)
ElastoDyn                                     71       PtfmRefyt            0             PtfmRefyt   - Lateral distance from the ground level [onshore], MSL [offshore wind or floating MHK], or seabed [fixed MHK] to the platform reference point (meters)
ElastoDyn                                     77       PBrIner(1)           200           PBrIner(1)  - Pitch bearing/actuator inertia, blade 1 (kg m^2)
ElastoDyn                                     78       PBrIner(2)           200           PBrIner(2)  - Pitch bearing/actuator inertia, blade 2 (kg m^2)
ElastoDyn                                     79       PBrIner(3)           200           PBrIner(3)  - Pitch bearing/actuator inertia, blade 3 (kg m^2) [unused for 2 blades]
ElastoDyn                                     80       BlPIner(1)           28578         BlPIner(1)  - Pitch inertia of an undeflected blade, blade 1 (kg m^2)
ElastoDyn                                     81       BlPIner(2)           28578         BlPIner(2)  - Pitch inertia of an undeflected blade, blade 2 (kg m^2)
ElastoDyn                                     82       BlPIner(3)           28578         BlPIner(3)  - Pitch inertia of an undeflected blade, blade 3 (kg m^2) [unused for 2 blades]
BeamDyn blade file                            10                            ------ Modal Damping [used only if damp_type=2] --------------------------------
BeamDyn blade file                            11       n_modes              3             n_modes     - Number of modal damping coefficients (-)
BeamDyn blade file                            12       zeta                 0.1, 0.2, 0.3 zeta        - Damping coefficients for mode 1 through n_modes
ServoDyn                                      9        PitNeut(1)           0             PitNeut(1)  - Blade 1 neutral pitch position--pitch spring moment is zero at this position *[unused when* **PCMode>0** and **t>=TPCOn** *]*
ServoDyn                                      10       PitNeut(2)           0             PitNeut(2)  - Blade 2 neutral pitch position--pitch spring moment is zero at this position *[unused when* **PCMode>0** and **t>=TPCOn** *]*
ServoDyn                                      11       PitNeut(3)           0             PitNeut(3)  - Blade 3 neutral pitch position--pitch spring moment is zero at this position *[unused when* **PCMode>0** and **t>=TPCOn** *]* *[unused for 2 blades]*
ServoDyn                                      12       PitSpr(1)            3.6E7         PitSpr(1)   - Blade 1 pitch spring constant
ServoDyn                                      13       PitSpr(2)            3.6E7         PitSpr(2)   - Blade 2 pitch spring constant
ServoDyn                                      14       PitSpr(3)            3.6E7         PitSpr(3)   - Blade 3 pitch spring constant *[unused for 2 blades]*
ServoDyn                                      15       PitDamp(1)           1.4E6         PitDamp(1)  - Blade 1 pitch damping constant
ServoDyn                                      16       PitDamp(2)           1.4E6         PitDamp(2)  - Blade 2 pitch damping constant
ServoDyn                                      17       PitDamp(3)           1.4E6         PitDamp(3)  - Blade 3 pitch damping constant *[unused for 2 blades]*
HydroDyn                                      \*       HstMod               1             HstMod      - Method of computing hydrostatic loads. (0: Up to the still water level. 1: Up to the instantaneous free surface) *[overwrite to 0 when WaveStMod = 0 in SeaState]*
FAST.Farm                                     35                            --- AMBIENT WIND: AMReX MODULE --- [used only for Mod_AmbWind=4]
FAST.Farm                                     36       WindDirPrefix        "inflow/ffboxes"   WindDirPrefix - Directory prefix of AMReX wind sub-volumes {0=low-res, 1+=high-res} (quoted string)
FAST.Farm                                     37       DirStartIndex        00110              DirStartIndex - AMReX sub-volume directory suffix to consider as time=0 (quoted string)
FAST.Farm                                     38       DT_Low-AMReX         2.0                DT_Low-AMReX  - Time step for low-resolution wind data interpolation; will be used as the global FAST.Farm time step (s) [>0.0]
FAST.Farm                                     39       DT_High-AMReX        1.0                DT_High-AMReX - Time step for high-resolution wind data interpolation (s) [>0.0]
FAST.Farm                                     50       NumDFull             DEFAULT            NumDFull      - Distance of full wake propagation, expressed as a multiple of RotorDiamRef [>0.0] or DEFAULT [DEFAULT=15]
FAST.Farm                                     51       NumDBuff             DEFAULT            NumDBuff      - Length of wake propagation buffer region, expressed as a multiple of RotorDiamRef [>=0.0] or DEFAULT [DEFAULT=5]
SoilDyn                                       all                           New module
============================================= ======== ==================== ========================================================================================================================================================================================================



============================================= ======== ==================== ========================================================================================================================================================================================================
Modified in OpenFAST `5.0.0`                             
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Module                                        Line     Flag Name            Example Value
============================================= ======== ==================== ========================================================================================================================================================================================================
AeroDyn blade file                            5                             BlSpn      BlCrvAC    BlSwpAC    BlCrvAng    BlTwist    BlChord    BlAFID    t_c      BlCb     BlCenBn     BlCenBt    BlCpn    BlCpt    BlCan    BlCat    BlCam
AeroDyn blade file                            6                             (m)        (m)        (m)        (deg)       (deg)      (m)        (-)       (-)      (-)      (m)         (m)        (-)      (-)      (-)      (-)      (-)
AeroDyn                                       \*                            ======  Hub Properties ============================================================================== [used only when MHK=1 or 2]
AeroDyn                                       \*                            ======  Nacelle Properties ========================================================================== [used only when MHK=1 or 2 or when NacelleDrag=True]
AeroDyn                                       \*                            ======  Tower Influence and Aerodynamics ============================================================ [used only when TwrPotent/=0, TwrShadow/=0, TwrAero=True, or MHK=1 or 2]
AeroDyn                                       \*       NumTwrNds            5     NumTwrNds     - Number of tower nodes used in the analysis  (-) [used only when TwrPotent/=0, TwrShadow/=0, TwrAero=True, or MHK=1 or 2]
AeroDyn                                       \*                            TwrElev        TwrDiam        TwrCd          TwrTI          TwrCb          TwrCp          TwrCa !TwrTI used only with TwrShadow=2, TwrCb/TwrCp/TwrCa used only with MHK=1 or 2
AeroDyn                                       \*                            (m)            (m)            (-)            (-)            (-)            (-)            (-)
============================================= ======== ==================== ========================================================================================================================================================================================================



============================================= ======== ==================== ========================================================================================================================================================================================================
Removed in OpenFAST `5.0.0`                             
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Module                                        Line     Flag Name            Example Value
============================================= ======== ==================== ========================================================================================================================================================================================================
AeroDyn                                       11       Buoyancy             False         Buoyancy           - Include buoyancy effects? (flag)
BeamDyn                                       \*                            ---------------------- PITCH ACTUATOR PARAMETERS -------------------------------
BeamDyn                                       \*       UsePitchAct          False         UsePitchAct - Whether a pitch actuator should be used (flag)
BeamDyn                                       \*       PitchJ               200           PitchJ      - Pitch actuator inertia (kg-m^2) [used only when UsePitchAct is true]
BeamDyn                                       \*       PitchK               20000000      PitchK      - Pitch actuator stiffness (kg-m^2/s^2) [used only when UsePitchAct is true]
BeamDyn                                       \*       PitchC               500000        PitchC      - Pitch actuator damping (kg-m^2/s) [used only when UsePitchAct is true]
ElastoDyn Blade Input File                    \*                            The PitchAxis column has been removed from the DISTRIBUTED BLADE PROPERTIES table. The table should now only have 5 columns: BlFract, StrcTwst, BMassDen, FlpStff, and EdgStff
FAST.Farm                                     50       NumPlanes            140           NumPlanes   - Number of wake planes (-) [>=2]
============================================= ======== ==================== ========================================================================================================================================================================================================

New Modules in v5.0.0
~~~~~~~~~~~~~~~~~~~~~

- SoilDyn -- a soil interaction module specifically designed to work with the RedWin DLL from NGI for soil interaction. Documentation for this module is limited.



OpenFAST v4.2.0 to OpenFAST v4.2.1
----------------------------------

No input file changes were made.



OpenFAST v4.1.x to OpenFAST v4.2.0
----------------------------------


============================================= ==== ================== ================================================================= =====================================================================================================================================================================================================================================================================================
Modified in OpenFAST `v4.2.0`
-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Module                                        Line  Flag Name         Change                                                             Example Value
============================================= ==== ================== ================================================================= =====================================================================================================================================================================================================================================================================================
FAST.Farm.fstf                                72   WAT_ScaleBox       default changed from `false` to `true`                            default            WAT_ScaleBox       - Flag to scale the input turbulence box to zero mean and unit standard deviation at every node [DEFAULT=True] (flag)
HydroDyn                                      na   Members section    Added optional `FDMod` `VnCOffA` `VnCOffB` `FDLoFScA` `FDLoFScB` 
                                                                                                                                        .. code-block::   

                                                                                                                                           -------------------- MEMBERS -------------------------------------------------
                                                                                                                                              2            NMembers       - Number of members (-)
                                                                                                                                           MemberID  MJointID1  MJointID2  MPropSetID1  MPropSetID2  MSecGeom    MSpinOrient   MDivSize   MCoefMod  MHstLMod   PropPot   FDMod    VnCOffA  VnCOffB  FDLoFScA FDLoFScB   [MCoefMod=1: use simple coeff table, 2: use depth-based coeff table, 3: use member-based coeff table]
                                                                                                                                             (-)        (-)        (-)         (-)          (-)      (switch)       (deg)        (m)      (switch)  (switch)   (flag)   (switch)   (Hz)     (Hz)       (-)      (-)
============================================= ==== ================== ================================================================= =====================================================================================================================================================================================================================================================================================


============================================= ==== ================== ====================================================================================================================================================================================================================
Added in OpenFAST `v4.2.0`
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Module                                        Line  Flag Name         Example Value
============================================= ==== ================== ====================================================================================================================================================================================================================
ElastoDyn                                     72   HubIner_Teeter     0   HubIner_Teeter - Hub inertia about teeter axis (2-blades) (kg m^2)
============================================= ==== ================== ====================================================================================================================================================================================================================



OpenFAST v4.1.1 to OpenFAST v4.1.2
----------------------------------

No input file changes were made.


OpenFAST v4.1.0 to OpenFAST v4.1.1
----------------------------------

No input file changes were made.


OpenFAST v4.0.5 to OpenFAST v4.1.0
----------------------------------
Supercontroller module has been removed from FAST.Farm.

============================================= ==== ================== ===============================================================================================================================================================================================================================================================================================================================================================================================================================================================
Removed in OpenFAST `v4.1.0`
-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Module                                        Line  Flag Name         Example Value
============================================= ==== ================== ===============================================================================================================================================================================================================================================================================================================================================================================================================================================================
FAST.Farm                                     7    UseSC              False         UseSC                 - Use a super controller? (flag)
FAST.Farm                                     11   na                 --- SUPER CONTROLLER --- [used only for UseSC=True]
FAST.Farm                                     12   SC_FileName        "SC_DLL.dll"  SC_FileName Name/location of the dynamic library {.dll [Windows] or .so [Linux]} containing the Super Controller algorithms (quoted string)
============================================= ==== ================== ===============================================================================================================================================================================================================================================================================================================================================================================================================================================================

Line numbers are not provided in the table below because the line numbers can change depending on the number of entries in the input files. Please refer to the User Documentation on the input files for examples.

============================================= ========= ================== ===============================================================================================================================================================================================================================================================================================================================================================================================================================================================
Added/Modified in OpenFAST `v4.1.0`
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Module                                        Change    Flag Name          Example Value
============================================= ========= ================== ===============================================================================================================================================================================================================================================================================================================================================================================================================================================================
HydroDyn                                      Modified  na                 ---------------- CYLINDRICAL MEMBER CROSS-SECTION PROPERTIES -------------------
HydroDyn                                      Modified  NPropSetsCyl       1   NPropSetsCyl    - Number of cylindrical member property sets (-)
HydroDyn                                      Added     na                 ---------------- RECTANGULAR MEMBER CROSS-SECTION PROPERTIES -------------------
HydroDyn                                      Added     NPropSetsRec       1   NPropSetsRec    - Number of rectangular member property sets (-)
HydroDyn                                      Added     na                 PropSetID    PropA      PropB    PropThck
HydroDyn                                      Added     na                    (-)        (m)        (m)       (m)
HydroDyn                                      Modified  na                 -------- SIMPLE CYLINDRICAL-MEMBER HYDRODYNAMIC COEFFICIENTS (model 1) ---------
HydroDyn                                      Added     na                 -------- SIMPLE RECTANGULAR-MEMBER HYDRODYNAMIC COEFFICIENTS (model 1) ---------
HydroDyn                                      Added     na                 SimplCdA SimplCdAMG SimplCdB SimplCdBMG SimplCaA SimplCaAMG SimplCaB SimplCaBMG SimplCp SimplCpMG SimplAxCd SimplAxCdMG SimplAxCa SimplAxCaMG SimplAxCp SimplAxCpMG SimplCb SimplCbMG
HydroDyn                                      Added     na                    (-)      (-)        (-)      (-)        (-)      (-)        (-)      (-)        (-)     (-)       (-)       (-)         (-)       (-)         (-)       (-)         (-)     (-)
HydroDyn                                      Modified  na                 ------ DEPTH-BASED CYLINDRICAL-MEMBER HYDRODYNAMIC COEFFICIENTS (model 2) -------
HydroDyn                                      Modified  NCoefDpthCyl       0   NCoefDpthCyl    - Number of depth-dependent cylindrical member coefficients (-)
HydroDyn                                      Added     na                 ------ DEPTH-BASED RECTANGULAR-MEMBER HYDRODYNAMIC COEFFICIENTS (model 2) -------
HydroDyn                                      Added     NCoefDpthRec       0   NCoefDpthRec    - Number of depth-dependent rectangular member coefficients (-)
HydroDyn                                      Added     na                 Dpth DpthCdA DpthCdAMG DpthCdB DpthCdBMG DpthCaA DpthCaAMG DpthCaB DpthCaBMG DpthCp DpthCpMG DpthAxCd DpthAxCdMG DpthAxCa DpthAxCaMG DpthAxCp DpthAxCpMG DpthCb DpthCbMG
HydroDyn                                      Added     na                  `(m)`  (-)     (-)       (-)     (-)       (-)     (-)       (-)     (-)       (-)    (-)      (-)      (-)        (-)      (-)        (-)      (-)        (-)    (-)
HydroDyn                                      Modified  na                 ------ MEMBER-BASED CYLINDRICAL-MEMBER HYDRODYNAMIC COEFFICIENTS (model 3) ------
HydroDyn                                      Modified  NCoefMembersCyl    0   NCoefMembersCyl - Number of member-based cylindrical member coefficients (-)
HydroDyn                                      Added     na                 ------ MEMBER-BASED RECTANGULAR-MEMBER HYDRODYNAMIC COEFFICIENTS (model 3) ------
HydroDyn                                      Added     NCoefMembersRec    0   NCoefMembersRec - Number of member-based rectangular member coefficients (-)
HydroDyn                                      Added     na                 MemberID MemberCdA1 MemberCdA2 MemberCdAMG1 MemberCdAMG2 MemberCdB1 MemberCdB2 MemberCdBMG1 MemberCdBMG2 MemberCaA1 MemberCaA2 MemberCaAMG1 MemberCaAMG2 MemberCaB1 MemberCaB2 MemberCaBMG1 MemberCaBMG2 MemberCp1 MemberCp2 MemberCpMG1 MemberCpMG2 MemberAxCd1 MemberAxCd2 MemberAxCdMG1 MemberAxCdMG2 MemberAxCa1 MemberAxCa2 MemberAxCaMG1 MemberAxCaMG2 MemberAxCp1 MemberAxCp2 MemberAxCpMG1 MemberAxCpMG2 MemberCb1 MemberCb2 MemberCbMG1 MemberCbMG2
HydroDyn                                      Added     na                 (-)      (-)        (-)        (-)          (-)          (-)        (-)        (-)          (-)          (-)        (-)        (-)          (-)          (-)        (-)        (-)          (-)          (-)       (-)       (-)         (-)         (-)         (-)         (-)           (-)           (-)         (-)         (-)           (-)           (-)         (-)         (-)           (-)           (-)       (-)       (-)         (-)
HydroDyn                                      Modified  na                 MemberID MJointID1 MJointID2 MPropSetID1 MPropSetID2 MSecGeom MSpinOrient MDivSize MCoefMod MHstLMod PropPot [MCoefMod=1: use simple coeff table, 2: use depth-based coeff table, 3: use member-based coeff table] [PropPot/=0 if member is modeled with potential-flow theory]
HydroDyn                                      Modified  na                 (-)      (-)       (-)       (-)         (-)         (switch) (deg)       (m)      (switch) (switch) (flag)
MoorDyn                                       Optional  na                 <Several new optional sections have been added. See note below>
SubDyn                                        Modified  na                 MemberID MJointID1 MJointID2 MPropSetID1 MPropSetID2 MType MSpin/COSMID ![MType={1c:beam circ., 1r:beam rect., 2:cable, 3:rigid, 4:beam arb., 5:spring}. COMSID={-1:none}]
SubDyn                                        Modified  na                 (-)      (-)       (-)       (-)         (-)         (-)   (deg/-)
SubDyn                                        Added     na                 ----------------- RECTANGULAR BEAM CROSS-SECTION PROPERTIES ---------------------------
SubDyn                                        Added     na                 0   NPropSets   - Number of structurally unique cross-sections (if 0 the following table is ignored)
SubDyn                                        Added     na                 PropSetID YoungE ShearG MatDens XsecSa XsecSb XsecT
SubDyn                                        Added     na                 (-)       (N/m2) (N/m2) (kg/m3) (m)    (m)    (m)
SubDyn                                        Modified  na                 PropSetID YoungE ShearG MatDens XsecA XsecAsx XsecAsy XsecJxx XsecJyy XsecJ0 XsecJt
SubDyn                                        Modified  na                 (-)       (N/m2) (N/m2) (kg/m3) (m2)  (m2)    (m2)    (m4)    (m4)    (m4)   (m4)
============================================= ========= ================== ===============================================================================================================================================================================================================================================================================================================================================================================================================================================================

MoorDyn changes
~~~~~~~~~~~~~~~

The *MoorDyn* input file now includes additional optional inputs, but is fully
backwards compatible.  For further information on the new inputs:

- coupling with the *SeaState* module for wave information, see example files:

   - `https://github.com/OpenFAST/r-test/tree/main/modules/moordyn/md_waterkin3 <https://github.com/OpenFAST/r-test/tree/main/modules/moordyn/md_waterkin3>`_ - full wave information from *SeaState* module
   - `https://github.com/OpenFAST/r-test/tree/main/modules/moordyn/md_waterkin2  <https://github.com/OpenFAST/r-test/tree/main/modules/moordyn/md_waterkin2>`_ - hybrid wave kinematics coupling with *SeaState* module

- vortex-induced vibration (VIV) - see `https://moordyn.readthedocs.io/en/latest/inputs.html#id2 <https://moordyn.readthedocs.io/en/latest/inputs.html#id2>`_


OpenFAST v4.0.4 to OpenFAST v4.0.5
----------------------------------

No input file changes were made.


OpenFAST v4.0.3 to OpenFAST v4.0.4
----------------------------------

No input file changes were made.


OpenFAST v4.0.2 to OpenFAST v4.0.3
----------------------------------

No input file changes were made.


OpenFAST v4.0.1 to OpenFAST v4.0.2
----------------------------------

No input file changes were made.


OpenFAST v4.0.0 to OpenFAST v4.0.1
----------------------------------

No input file changes are required.  MoorDyn can contain an option section for
`External Loads` (see the MoorDyn documentation for details `here <https://moordyn.readthedocs.io/en/latest/inputs.html#the-v2-input-file>`__).

============================================= ======== ==================== =================================================================================================================================================================================================
Modified in OpenFAST `v4.0.1`                             
-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Module                                        Line     Flag Name            Example Value
============================================= ======== ==================== =================================================================================================================================================================================================
MoorDyn                                       \*                            New optional sections for `EXTERNAL LOADS` (freeform file).  See MoorDyn documentation for details (`here <https://moordyn.readthedocs.io/en/latest/inputs.html#the-v2-input-file>`__)
============================================= ======== ==================== =================================================================================================================================================================================================

\*Exact line number depends on number and size of preceeding sections.


OpenFAST v3.5.5 to OpenFAST 4.0.0
---------------------------------

The HydroDyn module was split into HydroDyn and SeaState.  This results in a
completely new input file for SeaState, and complete revision of the HydroDyn
