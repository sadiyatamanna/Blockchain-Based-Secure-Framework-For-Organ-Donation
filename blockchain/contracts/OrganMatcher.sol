// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract OrganMatcher {
    struct Donor {
        string bloodGroup;
        string organType;
        uint age;
        string gender;
        string hlaType;
        string location;
        bool available;
        bool matched;
        string ipfsHash;
    }

    struct Recipient {
        string bloodGroup;
        string organType;
        uint age;
        string gender;
        string hlaType;
        string location;
        bool emergency;
        uint timestamp;
        address recipientAddress;
        string ipfsHash;
    }

    mapping(address => Donor) public donors;
    Recipient[] public recipients;
    
    // Mapping to track IPFS hashes for verification
    mapping(string => address) public ipfsHashToDonor;
    mapping(string => uint) public ipfsHashToRecipientIndex;

    event DonorRegistered(address indexed donor, string organType, string bloodGroup, string location, string ipfsHash);
    event RecipientRegistered(address indexed recipient, string organType, string bloodGroup, string location, string ipfsHash);
    event MatchCompleted(address indexed donor, address indexed recipient, string organType, string bloodGroup);
    event MatchFound(address donor, address recipient);

    function registerDonor(
        string memory bloodGroup,
        string memory organType,
        uint age,
        string memory gender,
        string memory hlaType,
        string memory location,
        string memory ipfsHash
    ) public {
        donors[msg.sender] = Donor(
            bloodGroup,
            organType,
            age,
            gender,
            hlaType,
            location,
            true,
            false,
            ipfsHash
        );
        // Track IPFS hash for verification
        ipfsHashToDonor[ipfsHash] = msg.sender;
        emit DonorRegistered(msg.sender, organType, bloodGroup, location, ipfsHash);
    }

    function registerRecipient(
        string memory bloodGroup,
        string memory organType,
        uint age,
        string memory gender,
        string memory hlaType,
        string memory location,
        bool emergency,
        string memory ipfsHash
    ) public {
        uint index = recipients.length;
        recipients.push(
            Recipient(
                bloodGroup,
                organType,
                age,
                gender,
                hlaType,
                location,
                emergency,
                block.timestamp,
                msg.sender,
                ipfsHash
            )
        );
        // Track IPFS hash for verification
        ipfsHashToRecipientIndex[ipfsHash] = index;
        emit RecipientRegistered(msg.sender, organType, bloodGroup, location, ipfsHash);
    }

    function matchDonor(address donorAddr) public returns (address) {
        Donor storage donor = donors[donorAddr];
        require(donor.available && !donor.matched, "Donor not available");

        Recipient memory selected;
        bool found = false;
        uint validPeriod = 30 days;
        uint nowTime = block.timestamp;

        // Emergency priority pass
        for (uint i = 0; i < recipients.length; i++) {
            if (_isMatch(donor, recipients[i]) && recipients[i].emergency) {
                if (nowTime - recipients[i].timestamp <= validPeriod) {
                    if (!found || recipients[i].timestamp < selected.timestamp) {
                        selected = recipients[i];
                        found = true;
                    }
                }
            }
        }

        // FIFO fallback
        if (!found) {
            for (uint i = 0; i < recipients.length; i++) {
                if (_isMatch(donor, recipients[i])) {
                    if (nowTime - recipients[i].timestamp <= validPeriod) {
                        if (!found || recipients[i].timestamp < selected.timestamp) {
                            selected = recipients[i];
                            found = true;
                        }
                    }
                }
            }
        }

        require(found, "No matching recipient found");

        donor.matched = true;
        donor.available = false;
        emit MatchCompleted(donorAddr, selected.recipientAddress, donor.organType, donor.bloodGroup);
        emit MatchFound(donorAddr, selected.recipientAddress);
        return selected.recipientAddress;
    }

    function _isMatch(Donor memory d, Recipient memory r) internal pure returns (bool) {
        return (
            keccak256(bytes(d.bloodGroup)) == keccak256(bytes(r.bloodGroup)) &&
            keccak256(bytes(d.organType)) == keccak256(bytes(r.organType)) &&
            keccak256(bytes(d.gender)) == keccak256(bytes(r.gender)) &&
            keccak256(bytes(d.hlaType)) == keccak256(bytes(r.hlaType)) &&
            keccak256(bytes(d.location)) == keccak256(bytes(r.location))
        );
    }
}