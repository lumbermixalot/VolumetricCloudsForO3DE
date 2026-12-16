
/*
* Copyright (c) Galib Arrieta (aka lumbermixalot@github, aka galibzon@github).
*
* SPDX-License-Identifier: Apache-2.0 OR MIT
*
*/

#include <AzCore/Serialization/SerializeContext.h>

#include <Atom/RPI.Public/FeatureProcessorFactory.h>
#include <Atom/RPI.Public/Scene.h>

#include <VolumetricClouds/VolumetricCloudsTypeIds.h>
#include <Renderer/Passes/CloudTextureComputePass.h>
#include <Renderer/Passes/CloudscapeComputePass.h>
#include <Renderer/Passes/CloudscapeRasterPass.h>
#include <Renderer/CloudTexturesComputeFeatureProcessor.h>
#include <Renderer/CloudTexturesDebugViewerFeatureProcessor.h>
#include <Renderer/CloudscapeFeatureProcessor.h>

#include "VolumetricCloudsSystemComponent.h"


namespace VolumetricClouds
{
    AZ_COMPONENT_IMPL(VolumetricCloudsSystemComponent, "VolumetricCloudsSystemComponent",
        VolumetricCloudsSystemComponentTypeId);

    void VolumetricCloudsSystemComponent::Reflect(AZ::ReflectContext* context)
    {
        CloudTexturesComputeFeatureProcessor::Reflect(context);
        CloudTexturesDebugViewerFeatureProcessor::Reflect(context);
        CloudscapeFeatureProcessor::Reflect(context);

        if (auto serializeContext = azrtti_cast<AZ::SerializeContext*>(context))
        {
            serializeContext->Class<VolumetricCloudsSystemComponent, AZ::Component>()
                ->Version(0)
                ;
        }
    }

    void VolumetricCloudsSystemComponent::GetProvidedServices(AZ::ComponentDescriptor::DependencyArrayType& provided)
    {
        provided.push_back(AZ_CRC_CE("VolumetricCloudsService"));
    }

    void VolumetricCloudsSystemComponent::GetIncompatibleServices(AZ::ComponentDescriptor::DependencyArrayType& incompatible)
    {
        incompatible.push_back(AZ_CRC_CE("VolumetricCloudsService"));
    }

    void VolumetricCloudsSystemComponent::GetRequiredServices(AZ::ComponentDescriptor::DependencyArrayType& required)
    {
        // Activate() registers passes with the pass system owned by RPI.
        required.push_back(AZ_CRC_CE("RPISystem"));
    }

    void VolumetricCloudsSystemComponent::GetDependentServices(AZ::ComponentDescriptor::DependencyArrayType& dependent)
    {
        // Optional. When CelestialCycle is enabled, activate after it so the night-sky
        // pass already exists and the cloud raster pass can be placed after it.
        dependent.push_back(AZ_CRC_CE("CelestialCycleSystemService"));
    }

    VolumetricCloudsSystemComponent::VolumetricCloudsSystemComponent()
    {
    }

    VolumetricCloudsSystemComponent::~VolumetricCloudsSystemComponent()
    {
    }

    void VolumetricCloudsSystemComponent::Init()
    {
    }

    void VolumetricCloudsSystemComponent::Activate()
    {
        auto* passSystem = AZ::RPI::PassSystemInterface::Get();
        AZ_Assert(passSystem, "Cannot get the pass system.");

        // Register volumetric clouds related custom passes
        passSystem->AddPassCreator(AZ::Name("CloudTextureComputePass"), &CloudTextureComputePass::Create);
        passSystem->AddPassCreator(AZ::Name("CloudscapeComputePass"), &CloudscapeComputePass::Create);
        passSystem->AddPassCreator(AZ::Name("CloudscapeRasterPass"), &CloudscapeRasterPass::Create);

        // Setup handler for load pass templates mappings
        m_loadTemplatesHandler = AZ::RPI::PassSystemInterface::OnReadyLoadTemplatesEvent::Handler([this]() { this->LoadPassTemplateMappings(); });
        passSystem->ConnectEvent(m_loadTemplatesHandler);

        if (auto* factory = AZ::RPI::FeatureProcessorFactory::Get())
        {
            factory->RegisterFeatureProcessor<CloudTexturesComputeFeatureProcessor>();
            factory->RegisterFeatureProcessor<CloudTexturesDebugViewerFeatureProcessor>();
            factory->RegisterFeatureProcessor<CloudscapeFeatureProcessor>();
        }
    }

    void VolumetricCloudsSystemComponent::LoadPassTemplateMappings()
    {
        auto* passSystem = AZ::RPI::PassSystemInterface::Get();
        AZ_Assert(passSystem, "Cannot get the pass system.");

        const char* passTemplatesFile = "Passes/VolumetricCloudsPassTemplates.azasset";
        passSystem->LoadPassTemplateMappings(passTemplatesFile);
    }

    void VolumetricCloudsSystemComponent::Deactivate()
    {
        m_loadTemplatesHandler.Disconnect();
        if (auto* factory = AZ::RPI::FeatureProcessorFactory::Get())
        {
            factory->UnregisterFeatureProcessor<CloudscapeFeatureProcessor>();
            factory->UnregisterFeatureProcessor<CloudTexturesDebugViewerFeatureProcessor>();
            factory->UnregisterFeatureProcessor<CloudTexturesComputeFeatureProcessor>();
        }
    }


} // namespace VolumetricClouds
