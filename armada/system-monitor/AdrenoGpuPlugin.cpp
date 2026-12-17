#include <KPluginFactory>

#include <QFile>
#include <systemstats/SensorContainer.h>
#include <systemstats/SensorObject.h>
#include <systemstats/SensorPlugin.h>
#include <systemstats/SensorProperty.h>

namespace
{
const auto gpuPath = QStringLiteral("/sys/class/devfreq/3d00000.gpu/");

QVariant readSensor(const QString &name, double scale)
{
    QFile file(gpuPath + name);
    if (!file.open(QIODevice::ReadOnly)) {
        return {};
    }

    bool ok = false;
    const auto value = file.readLine().trimmed().toULongLong(&ok);
    return ok ? QVariant(value / scale) : QVariant();
}

class AdrenoGpuPlugin : public KSysGuard::SensorPlugin
{
    Q_OBJECT

public:
    AdrenoGpuPlugin(QObject *parent, const QVariantList &args)
        : SensorPlugin(parent, args)
    {
        auto container = new KSysGuard::SensorContainer(QStringLiteral("gpu"), tr("GPU"), this);
        auto device = new KSysGuard::SensorObject(QStringLiteral("gpu0"), QStringLiteral("Adreno 829"), container);
        auto all = new KSysGuard::SensorObject(QStringLiteral("all"), tr("All GPUs"), container);

        m_usage = new KSysGuard::SensorProperty(QStringLiteral("usage"), tr("Usage"), device);
        m_allUsage = new KSysGuard::SensorProperty(QStringLiteral("usage"), tr("All GPUs Usage"), all);
        for (auto *sensor : {m_usage, m_allUsage}) {
            sensor->setUnit(KSysGuard::UnitPercent);
            sensor->setMin(0);
            sensor->setMax(100);
        }

        m_frequency = new KSysGuard::SensorProperty(QStringLiteral("coreFrequency"), tr("Frequency"), device);
        m_frequency->setUnit(KSysGuard::UnitMegaHertz);
    }

    void update() override
    {
        if (m_usage->isSubscribed() || m_allUsage->isSubscribed()) {
            const auto usage = readSensor(QStringLiteral("load"), 1.0);
            m_usage->setValue(usage);
            m_allUsage->setValue(usage);
        }

        if (m_frequency->isSubscribed()) {
            m_frequency->setValue(readSensor(QStringLiteral("cur_freq"), 1000000.0));
        }
    }

private:
    KSysGuard::SensorProperty *m_usage;
    KSysGuard::SensorProperty *m_allUsage;
    KSysGuard::SensorProperty *m_frequency;
};
}

K_PLUGIN_CLASS_WITH_JSON(AdrenoGpuPlugin, "metadata.json")

#include "AdrenoGpuPlugin.moc"
