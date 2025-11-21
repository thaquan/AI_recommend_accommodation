flowchart TD
    Start([Receive the list<br/>of found accommodations]) --> ShowInput[Total receive:<br/>50 accommodations from map<br/>Center point:<br/>Ex: Vung Tau<br/>Radius limit: 5km<br/>User preferences: near<br/>beach, quiet]

    ShowInput --> PrepareFilter[Prepare filtering:<br/>Create an empty result<br/>basket<br/>Remember maximum distance<br/>Remember user requirements]

    PrepareFilter --> StartLoop{Start checking<br/>each accommodation}

    StartLoop --> |Accommodation #1| GetLocation[Get the GPS coordinates<br/>of this accommodation]

    GetLocation --> CalcDistance[Calculate distance<br/>from accommodations to center<br/>using mathematical formula:<br/>Haversine]

    CalcDistance --> ShowDistance[Ex: Distance: 2.3km]

    ShowDistance --> CheckDistance{Is the distance<br/>too far<br/>2.3km vs 5km limit}

    CheckDistance --> |Too far<br/>compared to 5km| Skip1[Exclude this place<br/>Not suitable by distance]

    CheckDistance --> |Close<br/>within 5km| CheckTags{Does user<br/>have special requirements<br/>e.g, beachfront, quiet}

    CheckTags --> |NO| KeepIt[Meet basic requirements!<br/>Add to basket]

    CheckTags --> |YES| MatchTags[Check whether this place<br/>matches the user tags<br/>e.g, ]

    MatchTags --> HasMatch{Does it match<br/>at least one requirement?}

    HasMatch --> |NO match| Skip2[Exclude this place<br/>Missing required amenties]

    HasMatch --> |Match found| KeepIt

    KeepIt --> AddDistance[Store the calculated distance<br/>in this accommodation's data<br/>for ranking later]

    AddDistance --> AddToBasket[Add to result basket<br/>Count: 1, 2, 3, ...]

    AddToBasket --> NextPlace{Are there any<br/>accommodations left to check?}

    Skip1 --> NextPlace
    Skip2 --> NextPlace

    NextPlace --> |YES| GetLocation

    NextPlace --> |NO| ShowResult[Filtering result:<br/>From the origin 50<br/>12 suitable accommodations remain]

    ShowResult --> End([Send these 12 places<br/>to the ranking step])

    style Skip1 fill:#FFB6C1
    style Skip2 fill:#FFB6C1
    style KeepIt fill:#90EE90
    style CalcDistance fill:#FFE4B5
    style ShowResult fill:#E6E6FA