flowchart TD
    Start([Need to calculate the<br/>distance<br/>between two points on the<br/>map]) --> Input[Point A: Vung Tau 10.34°N, 107.08°E<br/>Point B: Hotel 10.35°N, 107.09°E]

    Input --> WhyNotStraight[Cannot use<br/>straight-line formula<br/>because Earth is spherical<br/>not flat!]

    WhyNotStraight --> UseHaversine[Use the Haversine formula:<br/>Calculate curved distance<br/>on the sphere]

    UseHaversine --> Step1[Step 1: Convert<br/>degrees to radians<br/>because the formula<br/>requires radians]

    Step1 --> Step2[Step2: Compute differences<br/>Delta latitude is 0.01<br/>degrees<br/>Delta longitude is 0.01<br/>degrees]

    Step2 --> Step3[Step 3: Apply the formula:<br/>Compute value a using<br/>since of half delta latitude<br/>cosine of both latitudes<br/>and sine of half delta<br/>longitude]

    Step3 --> Step4[Step 4: Compute angle c<br/>which is twice the arcsine<br/>of the square root of a]
    
    Step4 --> Step5[Step 5: Compute final distance<br/>by multiplying Earth radius<br/>with angle c<br/>Earth radius is 6371 km]
    
    Step5 --> Result[Result:<br/>Distance is 1.52 km<br/>Accuracy greater than 99.5 percent]
    
    Result --> End([Return the distance<br/>to the filtering step])
    
    style WhyNotStraight fill:#FFE4B5
    style Step3 fill:#FFB6C1
    style Result fill:#90EE90